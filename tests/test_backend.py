import json
import os
import shutil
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
from backend.config import FEATURES, TestingConfig, get_config
from backend.extensions import get_ml_state
from backend.services.biomass_utilization import calculate_utilization
from backend.services.database import get_database_statistics, query_table, save_deal
from backend.services.industry_matching import (
    calculate_company_deal,
    haversine_distance,
    match_industries_for_biomass,
)
from backend.utils.helpers import (
    apply_scenario_adjustments,
    synthesize_unarchived_features,
)
from backend.utils.validators import (
    parse_float,
    parse_int,
    validate_confirm_deal_payload,
    validate_predict_params,
)


class BackendArchitectureTests(unittest.TestCase):
    """Application factory, configuration, blueprint, and startup tests."""

    def test_factory_and_blueprints(self):
        app = create_app({"TESTING": True})
        self.assertTrue(app.config["TESTING"])
        self.assertEqual(app.config["SECRET_KEY"], TestingConfig.SECRET_KEY)
        self.assertIsNone(app.extensions.get("biomass_state"))
        expected_blueprints = {
            "pages",
            "prediction",
            "marketplace",
            "historical",
            "xai",
            "database",
            "media",
        }
        self.assertTrue(expected_blueprints.issubset(set(app.blueprints.keys())))

    def test_config_selection(self):
        from unittest.mock import patch
        from backend.config import ProductionConfig

        self.assertEqual(get_config("testing"), TestingConfig)
        self.assertIn("DATA_PATH", dir(TestingConfig))
        self.assertEqual(len(TestingConfig.FEATURES), 9)

        with patch.dict(os.environ, {"FLASK_ENV": "production"}, clear=False):
            os.environ.pop("APP_ENV", None)
            self.assertEqual(get_config(), ProductionConfig)

        with patch.dict(os.environ, {"APP_ENV": "production"}, clear=False):
            os.environ.pop("FLASK_ENV", None)
            self.assertEqual(get_config(), ProductionConfig)

        with patch.dict(
            os.environ,
            {"FLASK_ENV": "production", "DATABASE_PATH": "/tmp/custom_render_disk/db.sqlite"},
            clear=False,
        ):
            prod_app = create_app()
            self.assertFalse(prod_app.config["DEBUG"])
            self.assertFalse(prod_app.config["TEMPLATES_AUTO_RELOAD"])
            self.assertEqual(
                prod_app.config["DATABASE_PATH"], "/tmp/custom_render_disk/db.sqlite"
            )

    def test_ml_state_loads_pretrained_without_retraining(self):
        app = create_app({"TESTING": True})
        with app.app_context():
            state = get_ml_state(app)
            self.assertEqual(len(state.districts), 11)
            self.assertEqual(len(state.years), 18)
            self.assertIn("hybrid", state.available_models)
            self.assertIn("rf", state.available_models)
            self.assertIn("xgb", state.available_models)
            # Confirm estimators were reused directly from hybrid VotingRegressor
            named = getattr(state.hybrid_model, "named_estimators_", {})
            self.assertIs(state.rf_model, named.get("random_forest"))
            self.assertIs(state.xgb_model, named.get("xgboost"))


class ServiceAndUtilsTests(unittest.TestCase):
    """Unit tests for utilization math, industry matching, helpers, and validators."""

    def test_biomass_utilization_math(self):
        res = calculate_utilization(shell_biomass_kg_ha=200.0, area_thousand_ha=1.0)
        self.assertAlmostEqual(res["area_ha"], 1000.0)
        self.assertAlmostEqual(res["total_biomass_kg"], 200000.0)
        self.assertAlmostEqual(res["total_biomass_tonnes"], 200.0)
        self.assertAlmostEqual(res["briquettes_tonnes"], 170.0)
        self.assertAlmostEqual(res["biochar_tonnes"], 70.0)
        self.assertGreater(res["electricity_mwh"], 0.0)
        self.assertGreater(res["co2_avoided_tonnes"], 0.0)

    def test_industry_matching_and_deal_math(self):
        dist = haversine_distance(14.6819, 77.6006, 14.9125, 78.0125)
        self.assertGreater(dist, 0.0)

        matches = match_industries_for_biomass(
            origin_district="Ananthapur",
            raw_wastage_tonnes=100.0,
            max_radius_km=250.0,
            product_preference="all",
        )
        self.assertGreater(matches["total_matched"], 0)
        distances = [f["distance_km"] for f in matches["matched_factories"]]
        self.assertEqual(distances, sorted(distances))

        first_id = matches["matched_factories"][0]["factory_id"]
        deal = calculate_company_deal("Ananthapur", first_id, 100.0, "all")
        self.assertIsNotNone(deal)
        self.assertEqual(deal["factory_id"], first_id)
        self.assertIsNone(calculate_company_deal("Ananthapur", "invalid-id", 100.0))

    def test_validators_and_helpers(self):
        self.assertEqual(parse_float("bad", 50.0), 50.0)
        self.assertEqual(parse_float("12.5", 50.0), 12.5)
        self.assertEqual(parse_int("bad", 2017), 2017)
        self.assertEqual(parse_int("5", 50, min_value=10), 10)

        place, area, unit, soil, weather, model = validate_predict_params(
            {"place": "Chittoor", "area": "invalid"}
        )
        self.assertEqual(place, "Chittoor")
        self.assertEqual(area, 50.0)
        self.assertEqual((unit, soil, weather, model), ("acres", "normal", "normal", "hybrid"))

        ok, err = validate_confirm_deal_payload({"origin_district": "Ananthapur"})
        self.assertFalse(ok)
        self.assertIn("Missing required deal fields", err)

        base = {f: 1.0 for f in FEATURES}
        base.update(
            {
                "mean_temperature_C": 30.0,
                "mean_relative_humidity_pct": 70.0,
                "mean_root_zone_soil_wetness": 0.5,
                "annual_precipitation_mm": 600.0,
                "mean_ndvi": 0.4,
            }
        )
        dry_drought = apply_scenario_adjustments(base, "dry", "drought")
        self.assertLess(dry_drought["mean_root_zone_soil_wetness"], base["mean_root_zone_soil_wetness"])
        self.assertGreater(dry_drought["mean_temperature_C"], base["mean_temperature_C"])

        synth = synthesize_unarchived_features("Ananthapur", 2025, {"Ananthapur": base}, base)
        self.assertAlmostEqual(synth["mean_temperature_C"], 30.3)


class RouteIntegrationAndErrorTests(unittest.TestCase):
    """End-to-end integration tests across routes, APIs, errors, and isolated DB."""

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.temp_db = os.path.join(self.tmpdir.name, "test_groundnut_biomass.db")
        prod_db = os.path.join(PROJECT_ROOT, "data", "database", "groundnut_biomass.db")
        shutil.copy2(prod_db, self.temp_db)

        self.app = create_app({"TESTING": True, "DATABASE_PATH": self.temp_db})
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_all_page_and_media_routes(self):
        for path in ["/", "/predict", "/marketplace", "/comparison", "/xai", "/historical", "/database"]:
            resp = self.client.get(path)
            self.assertEqual(resp.status_code, 200, f"GET {path} failed")

        for media_path in [
            "/outputs/model_comparison_metrics.png",
            "/figures/model_comparison_metrics.png",
            "/outputs/xai_global_feature_importance.png",
        ]:
            resp = self.client.get(media_path)
            self.assertEqual(resp.status_code, 200, f"GET {media_path} failed")
            resp.close()

    def test_prediction_xai_and_historical_workflows(self):
        for model_key in ["hybrid", "rf", "xgb"]:
            resp = self.client.post(
                "/predict",
                data={
                    "place": "Kadapa YSR",
                    "area": "25",
                    "unit": "hectares",
                    "soil_condition": "irrigated",
                    "weather_condition": "abundant",
                    "model": model_key,
                },
            )
            self.assertEqual(resp.status_code, 200)
            self.assertIn("Kadapa YSR", resp.data.decode("utf-8"))

        resp_xai = self.client.post("/xai", data={"district": "Chittoor", "year": "2016"})
        self.assertEqual(resp_xai.status_code, 200)
        self.assertIn("Chittoor (2016)", resp_xai.data.decode("utf-8"))

        resp_hist_arch = self.client.post(
            "/historical", data={"district": "Ananthapur", "year": "2017", "model": "hybrid"}
        )
        self.assertEqual(resp_hist_arch.status_code, 200)
        self.assertIn("Verified Ground Truth", resp_hist_arch.data.decode("utf-8"))

        resp_hist_custom = self.client.post(
            "/historical", data={"district": "Ananthapur", "year": "2026", "model": "hybrid"}
        )
        self.assertEqual(resp_hist_custom.status_code, 200)
        self.assertIn("Custom Year Simulation", resp_hist_custom.data.decode("utf-8"))

    def test_marketplace_and_database_isolated(self):
        r_match = self.client.get("/api/match_industries?district=Ananthapur&biomass=100&radius=250&product=all")
        self.assertEqual(r_match.status_code, 200)
        match_data = json.loads(r_match.data)
        self.assertGreater(match_data["total_matched"], 0)

        first_fac = match_data["matched_factories"][0]
        r_deal = self.client.get(
            f"/api/calculate_deal?district=Ananthapur&factory_id={first_fac['factory_id']}&biomass=100&product=all"
        )
        self.assertEqual(r_deal.status_code, 200)
        deal_data = json.loads(r_deal.data)
        self.assertEqual(deal_data["factory_id"], first_fac["factory_id"])

        r_deal_404 = self.client.get("/api/calculate_deal?district=Ananthapur&factory_id=does-not-exist")
        self.assertEqual(r_deal_404.status_code, 404)

        # Confirm deal persists to isolated temp DB, never production DB
        confirm_payload = {
            "origin_district": "Ananthapur",
            "factory_id": first_fac["factory_id"],
            "name": first_fac["name"],
            "category": first_fac["category"],
            "distance_km": first_fac["distance_km"],
            "raw_wastage_tonnes": 100.0,
            "product_offered": first_fac["product_offered"],
            "product_quantity_tonnes": first_fac["product_quantity_tonnes"],
            "buying_price_per_tonne_inr": first_fac["buying_price_per_tonne_inr"],
            "freight_rate_per_tonne": 250.0 + 4.5 * first_fac["distance_km"],
            "transport_cost_inr": first_fac["transport_cost_inr"],
            "processing_cost_inr": first_fac["processing_cost_inr"],
            "gross_revenue_inr": first_fac["gross_revenue_inr"],
            "producer_net_profit_inr": first_fac["producer_net_profit_inr"],
            "factory_total_benefit_inr": first_fac["factory_total_benefit_inr"],
            "co2_avoided_tonnes": first_fac["co2_avoided_tonnes"],
        }
        before_count = get_database_statistics(db_path=self.temp_db)["table_stats"][6]["row_count"]
        r_confirm = self.client.post("/api/confirm_deal", json=confirm_payload)
        self.assertEqual(r_confirm.status_code, 200)
        confirm_json = json.loads(r_confirm.data)
        self.assertEqual(confirm_json["status"], "success")
        self.assertTrue(confirm_json["deal_reference"].startswith("DEAL-AP-"))

        after_count = get_database_statistics(db_path=self.temp_db)["table_stats"][6]["row_count"]
        self.assertEqual(after_count, before_count + 1)

        r_db = self.client.get("/database?table=confirmed_offtake_deals&limit=25")
        self.assertEqual(r_db.status_code, 200)
        self.assertIn(confirm_json["deal_reference"], r_db.data.decode("utf-8"))

    def test_error_handlers_html_and_json(self):
        # 404 HTML vs API JSON
        r_404_html = self.client.get("/missing-page")
        self.assertEqual(r_404_html.status_code, 404)
        self.assertIn("Agricultural Field Record Not Found", r_404_html.data.decode("utf-8"))

        r_404_json = self.client.get("/api/nonexistent")
        self.assertEqual(r_404_json.status_code, 404)
        self.assertIn("error", json.loads(r_404_json.data))

        # 405 Method Not Allowed
        r_405_json = self.client.get("/api/confirm_deal")
        self.assertEqual(r_405_json.status_code, 405)
        self.assertIn("error", json.loads(r_405_json.data))

        r_405_html = self.client.delete("/predict")
        self.assertEqual(r_405_html.status_code, 405)

        # 400 Bad Request on invalid confirm_deal payload
        r_400_json = self.client.post("/api/confirm_deal", json={"bad": "payload"})
        self.assertEqual(r_400_json.status_code, 400)
        self.assertIn("error", json.loads(r_400_json.data))

        # 500 Internal Server Error HTML & JSON
        err_app = create_app({"TESTING": True, "PROPAGATE_EXCEPTIONS": False})

        @err_app.route("/boom")
        def boom():
            raise RuntimeError("Synthetic failure")

        @err_app.route("/api/boom")
        def api_boom():
            raise RuntimeError("Synthetic API failure")

        err_client = err_app.test_client()
        r_500_html = err_client.get("/boom")
        self.assertEqual(r_500_html.status_code, 500)
        self.assertIn("Calculation Engine Encountered an Error", r_500_html.data.decode("utf-8"))

        r_500_json = err_client.get("/api/boom")
        self.assertEqual(r_500_json.status_code, 500)
        self.assertEqual(json.loads(r_500_json.data)["error"], "Internal server error.")


if __name__ == "__main__":
    unittest.main(verbosity=2)
