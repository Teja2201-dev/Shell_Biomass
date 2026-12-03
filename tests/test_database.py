import json
import os
import shutil
import sqlite3
import sys
import tempfile
import unittest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND_ROOT = os.path.join(PROJECT_ROOT, "02_BACKEND")
for _path in (BACKEND_ROOT, PROJECT_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

os.environ["MPLCONFIGDIR"] = os.path.join(PROJECT_ROOT, ".matplotlib_cache")

from backend import create_app
from backend.database import (
    ALLOWED_TABLES,
    DatabaseConnectionError,
    DatabaseManager,
    DatabaseService,
    DatabaseValidationError,
    check_database_integrity,
    get_database_statistics,
    get_migration_status,
    init_database,
    query_table,
    run_migrations,
)
from backend.database.seed import seed_database

PROD_DB_PATH = os.path.join(PROJECT_ROOT, "data", "database", "groundnut_biomass.db")


class ConnectionAndTransactionTests(unittest.TestCase):
    """Tests for explicit connection lifecycle, closing, and transaction atomicity."""

    def test_missing_db_rejected_by_default_runtime_manager(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            missing_db = os.path.join(tmpdir, "missing.db")
            manager = DatabaseManager(db_path=missing_db, allow_create_file=False)
            with self.assertRaises(DatabaseConnectionError):
                with manager.connection():
                    pass

            # Normal Flask app + /database request against missing DB must not auto-seed it
            app = create_app({"TESTING": True, "DATABASE_PATH": missing_db, "PROPAGATE_EXCEPTIONS": True})
            with self.assertRaises(DatabaseConnectionError):
                app.test_client().get("/database")
            self.assertFalse(os.path.exists(missing_db))

    def test_connection_closes_cleanly_and_transactions_commit_or_rollback(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            temp_db = os.path.join(tmpdir, "tx_test.db")
            init_database(db_path=temp_db)
            manager = DatabaseManager(db_path=temp_db, allow_create_file=False)

            captured_conn = None
            with manager.connection() as conn:
                captured_conn = conn
                self.assertEqual(conn.execute("PRAGMA foreign_keys;").fetchone()[0], 1)

            with self.assertRaises(sqlite3.ProgrammingError):
                captured_conn.execute("SELECT 1;")

            # Commit succeeds
            with manager.transaction() as conn:
                conn.execute(
                    "INSERT INTO districts (dist_code, dist_name, region, latitude, longitude) "
                    "VALUES (?, ?, ?, ?, ?);",
                    (91, "CommitDistrict", "Coastal", 16.5, 81.2),
                )

            # Rollback reverts partial write cleanly
            with self.assertRaises(RuntimeError):
                with manager.transaction() as conn:
                    conn.execute(
                        "INSERT INTO districts (dist_code, dist_name, region, latitude, longitude) "
                        "VALUES (?, ?, ?, ?, ?);",
                        (92, "RollbackDistrict", "Rayalaseema", 14.5, 78.2),
                    )
                    raise RuntimeError("Simulated mid-transaction error")

            with manager.connection() as conn:
                names = [r[0] for r in conn.execute("SELECT dist_name FROM districts;").fetchall()]
            self.assertEqual(names, ["CommitDistrict"])


class SchemaMigrationAndSeedingTests(unittest.TestCase):
    """Tests for schema initialization, ordered versioned migrations, and idempotent seeding."""

    def test_fresh_migrations_and_idempotent_reruns(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            fresh_db = os.path.join(tmpdir, "fresh.db")

            report_1 = run_migrations(db_path=fresh_db)
            self.assertEqual(report_1.current_version, "002")
            self.assertEqual(report_1.applied_versions, ("001", "002"))
            self.assertEqual(report_1.newly_applied, ("001", "002"))
            self.assertEqual(report_1.pending_versions, ())

            report_2 = run_migrations(db_path=fresh_db)
            self.assertEqual(report_2.newly_applied, ())
            self.assertEqual(report_2.applied_versions, ("001", "002"))

            status = get_migration_status(db_path=fresh_db)
            self.assertEqual(status.current_version, "002")

            integrity = check_database_integrity(db_path=fresh_db)
            self.assertTrue(integrity["sqlite_integrity_ok"])
            self.assertEqual(integrity["missing_indexes"], [])
            self.assertIn("idx_util_dist_year", integrity["present_indexes"])
            self.assertIn("idx_deals_factory_status", integrity["present_indexes"])

    def test_migrations_and_seeding_preserve_existing_records_idempotently(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            copy_db = os.path.join(tmpdir, "prod_copy.db")
            shutil.copy2(PROD_DB_PATH, copy_db)

            before_stats = get_database_statistics(db_path=copy_db)
            before_counts = {t["table_name"]: t["row_count"] for t in before_stats["table_stats"]}
            self.assertEqual(
                before_counts,
                {
                    "districts": 11,
                    "biomass_observations": 198,
                    "model_benchmarks": 4,
                    "industrial_off_takers": 23,
                    "district_utilization_summaries": 11,
                    "shap_feature_attributions": 9,
                    "confirmed_offtake_deals": 3,
                },
            )

            report = run_migrations(db_path=copy_db)
            self.assertEqual(report.applied_versions, ("001", "002"))

            after_stats = get_database_statistics(db_path=copy_db)
            self.assertEqual(after_stats["total_tables"], 7)
            after_counts = {t["table_name"]: t["row_count"] for t in after_stats["table_stats"]}
            self.assertEqual(after_counts, before_counts)

            integrity = check_database_integrity(db_path=copy_db)
            self.assertTrue(integrity["sqlite_integrity_ok"])
            self.assertEqual(integrity["foreign_key_violations"], [])
            self.assertEqual(integrity["orphan_observations"], 0)
            self.assertEqual(integrity["orphan_deals"], 0)

    def test_seed_database_is_idempotent_and_preserves_confirmed_deals(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            seeded_db = os.path.join(tmpdir, "seeded.db")
            counts_first = seed_database(db_path=seeded_db)
            self.assertEqual(counts_first["districts"], 11)
            self.assertEqual(counts_first["biomass_observations"], 198)
            self.assertEqual(counts_first["model_benchmarks"], 4)
            self.assertEqual(counts_first["industrial_off_takers"], 23)
            self.assertEqual(counts_first["confirmed_offtake_deals"], 3)

            svc = DatabaseService(db_path=seeded_db)
            factory = svc.industries.list_all()[0]
            custom_ref = svc.save_deal(
                {
                    "origin_district": "Ananthapur",
                    "factory_id": factory["id"],
                    "name": factory["name"],
                    "category": factory["category"],
                    "distance_km": 42.0,
                    "raw_wastage_tonnes": 60.0,
                    "product_offered": "Biomass Briquettes",
                    "product_quantity_tonnes": 51.0,
                    "buying_price_per_tonne_inr": 6500.0,
                    "transport_cost_inr": 15000.0,
                    "processing_cost_inr": 80000.0,
                    "gross_revenue_inr": 331500.0,
                    "producer_net_profit_inr": 236500.0,
                    "factory_total_benefit_inr": 95000.0,
                    "co2_avoided_tonnes": 100.0,
                }
            )

            counts_second = seed_database(db_path=seeded_db)
            self.assertEqual(counts_second["districts"], 11)
            self.assertEqual(counts_second["biomass_observations"], 198)
            self.assertEqual(counts_second["confirmed_offtake_deals"], 4)
            self.assertIsNotNone(svc.deals.get_by_reference(custom_ref))


class RepositorySearchPaginationAndIntegrityTests(unittest.TestCase):
    """Tests verifying parameterized search fix, pagination, allowlists, and domain repositories."""

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.temp_db = os.path.join(self.tmpdir.name, "repo_test.db")
        shutil.copy2(PROD_DB_PATH, self.temp_db)
        self.service = DatabaseService(db_path=self.temp_db)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_search_filters_rows_and_blocks_sql_injection(self):
        all_rows = query_table("biomass_observations", limit=200, db_path=self.temp_db)
        self.assertEqual(len(all_rows), 198)

        filtered = query_table(
            "biomass_observations",
            limit=200,
            search="Ananthapur",
            db_path=self.temp_db,
        )
        self.assertEqual(len(filtered), 18)
        self.assertTrue(all(r["dist_name"] == "Ananthapur" for r in filtered))

        year_filtered = query_table(
            "biomass_observations",
            limit=200,
            search="2017",
            db_path=self.temp_db,
        )
        self.assertEqual(len(year_filtered), 11)
        self.assertTrue(all(r["year"] == 2017 for r in year_filtered))

        cement_rows = query_table(
            "industrial_off_takers",
            limit=100,
            search="Cement",
            db_path=self.temp_db,
        )
        self.assertGreater(len(cement_rows), 0)
        self.assertLess(len(cement_rows), 23)

        # LIKE wildcards and SQL injection strings are treated strictly as literal search values
        wildcard_rows = query_table("districts", limit=50, search="%", db_path=self.temp_db)
        self.assertEqual(wildcard_rows, [])

        injection_rows = query_table(
            "biomass_observations",
            limit=50,
            search="' OR '1'='1",
            db_path=self.temp_db,
        )
        self.assertEqual(injection_rows, [])

    def test_pagination_sorting_and_invalid_identifier_rejection(self):
        page1 = self.service.query_table(
            "districts", limit=5, offset=0, sort_by="dist_name", sort_desc=False, strict_table=True
        )
        page2 = self.service.query_table(
            "districts", limit=5, offset=5, sort_by="dist_name", sort_desc=False, strict_table=True
        )
        page3 = self.service.query_table(
            "districts", limit=5, offset=10, sort_by="dist_name", sort_desc=False, strict_table=True
        )
        self.assertEqual(len(page1), 5)
        self.assertEqual(len(page2), 5)
        self.assertEqual(len(page3), 1)
        combined = [r["dist_name"] for r in (*page1, *page2, *page3)]
        self.assertEqual(combined, sorted(combined))

        with self.assertRaises(DatabaseValidationError):
            self.service.query_table("users; DROP TABLE districts;--", strict_table=True)

        with self.assertRaises(DatabaseValidationError):
            self.service.query_table("districts", sort_by="id; DROP TABLE districts", strict_table=True)

    def test_domain_repositories_and_foreign_key_enforcement(self):
        best = self.service.benchmarks.get_best_model()
        self.assertIsNotNone(best)
        self.assertEqual(best["model_name"], "Improved Hybrid Model")
        self.assertAlmostEqual(best["mae_kg_ha"], 71.4475, places=4)

        ananthapur_obs = self.service.biomass.list_observations(district="Ananthapur", year=2017)
        self.assertEqual(len(ananthapur_obs), 1)
        self.assertAlmostEqual(ananthapur_obs[0]["estimated_shell_biomass_kg_ha"], 215.038, places=3)

        # Invalid factory_id fails validation cleanly instead of creating orphan deal
        with self.assertRaises(DatabaseValidationError):
            self.service.save_deal(
                {
                    "origin_district": "Ananthapur",
                    "factory_id": "nonexistent-factory-id",
                    "name": "Missing Factory",
                    "category": "Unknown",
                    "distance_km": 10.0,
                    "raw_wastage_tonnes": 10.0,
                    "product_offered": "Biomass Briquettes",
                    "product_quantity_tonnes": 8.5,
                    "buying_price_per_tonne_inr": 6000.0,
                    "transport_cost_inr": 2950.0,
                    "processing_cost_inr": 15725.0,
                    "gross_revenue_inr": 51000.0,
                    "producer_net_profit_inr": 32325.0,
                    "factory_total_benefit_inr": 10000.0,
                    "co2_avoided_tonnes": 15.0,
                }
            )

        factory = self.service.industries.get_by_id("ind-cem-01")
        self.assertIsNotNone(factory)
        deal_payload = {
            "origin_district": "Ananthapur",
            "factory_id": factory["id"],
            "name": factory["name"],
            "category": factory["category"],
            "distance_km": 64.0,
            "raw_wastage_tonnes": 100.0,
            "product_offered": "Biomass Briquettes",
            "product_quantity_tonnes": 85.0,
            "buying_price_per_tonne_inr": 6850.0,
            "transport_cost_inr": 45730.0,
            "processing_cost_inr": 157250.0,
            "gross_revenue_inr": 582250.0,
            "producer_net_profit_inr": 379270.0,
            "factory_total_benefit_inr": 139570.0,
            "co2_avoided_tonnes": 181.0,
        }
        ref1 = self.service.save_deal(deal_payload)
        ref2 = self.service.save_deal(deal_payload)
        self.assertNotEqual(ref1, ref2)
        self.assertTrue(self.service.deals.update_status(ref1, "Executed"))
        self.assertEqual(self.service.deals.get_by_reference(ref1)["deal_status"], "Executed")

    def test_database_explorer_search_and_confirm_deal_routes(self):
        app = create_app({"TESTING": True, "DATABASE_PATH": self.temp_db})
        client = app.test_client()

        resp = client.get("/database?table=biomass_observations&search=Chittoor&limit=100")
        self.assertEqual(resp.status_code, 200)
        html = resp.data.decode("utf-8")
        self.assertIn("Showing 18 of 198 records", html)
        self.assertIn("Chittoor", html)
        self.assertNotIn("Ananthapur", html)

        # Invalid factory_id on /api/confirm_deal returns HTTP 400
        bad_deal = {
            "origin_district": "Ananthapur",
            "factory_id": "invalid-factory",
            "name": "Fake Factory",
            "category": "Cement",
            "distance_km": 20.0,
            "raw_wastage_tonnes": 50.0,
            "product_offered": "Biomass Briquettes",
            "product_quantity_tonnes": 42.5,
            "buying_price_per_tonne_inr": 6500.0,
            "transport_cost_inr": 17000.0,
            "processing_cost_inr": 78625.0,
            "gross_revenue_inr": 276250.0,
            "producer_net_profit_inr": 180625.0,
            "factory_total_benefit_inr": 70000.0,
            "co2_avoided_tonnes": 85.0,
        }
        r_bad = client.post("/api/confirm_deal", json=bad_deal)
        self.assertEqual(r_bad.status_code, 400)
        self.assertIn("error", json.loads(r_bad.data))


if __name__ == "__main__":
    unittest.main(verbosity=2)
