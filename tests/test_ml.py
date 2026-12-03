import importlib
import json
import os
import pickle
import sys
import tempfile
import unittest
from unittest.mock import patch

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _path in (
    os.path.join(PROJECT_ROOT, "03_ML_PIPELINE"),
    os.path.join(PROJECT_ROOT, "02_BACKEND"),
    PROJECT_ROOT,
):
    if _path not in sys.path:
        sys.path.insert(0, _path)

os.environ["MPLCONFIGDIR"] = os.path.join(PROJECT_ROOT, ".matplotlib_cache")

from backend import create_app
from backend.config import FEATURES, TestingConfig
from backend.extensions import get_ml_state
from backend.ml.evaluation import compute_regression_metrics
from backend.ml.feature_engineering import build_feature_frame
from backend.ml.loader import load_hybrid_artifact
from backend.ml.registry import ModelRegistry
from backend.ml.schemas import (
    DatasetValidationError,
    ModelArtifactError,
    PredictionError,
)


class MLArtifactLoaderAndRegistryTests(unittest.TestCase):
    """Tests for pre-trained model loading, caching, error handling, and zero startup training."""

    def setUp(self):
        ModelRegistry.clear_cache()

    def tearDown(self):
        ModelRegistry.clear_cache()

    def test_startup_loads_pretrained_artifacts_without_fitting(self):
        with (
            patch("sklearn.ensemble.RandomForestRegressor.fit") as rf_fit,
            patch("xgboost.XGBRegressor.fit") as xgb_fit,
            patch("sklearn.ensemble.ExtraTreesRegressor.fit") as et_fit,
            patch("sklearn.ensemble.VotingRegressor.fit") as voting_fit,
        ):
            app = create_app({"TESTING": True})
            with app.app_context():
                state = get_ml_state(app)

        rf_fit.assert_not_called()
        xgb_fit.assert_not_called()
        et_fit.assert_not_called()
        voting_fit.assert_not_called()

        self.assertEqual(tuple(state.artifact_metadata["feature_names"]), tuple(FEATURES))
        self.assertEqual(
            state.artifact_metadata["sha256"],
            "efccb1a18e647fb0d068389647db8f8569a0f69dc4a42dc494995b573e6cf68c",
        )
        self.assertIn("hybrid", state.available_models)
        self.assertIn("rf", state.available_models)
        self.assertIn("xgb", state.available_models)

    def test_registry_caches_loaded_bundle_across_calls(self):
        with patch("pickle.load", wraps=pickle.load) as mock_pickle_load:
            first = ModelRegistry.get_or_load_bundle(TestingConfig.MODEL_PATH, use_cache=True)
            second = ModelRegistry.get_or_load_bundle(TestingConfig.MODEL_PATH, use_cache=True)

        self.assertIs(first, second)
        self.assertEqual(mock_pickle_load.call_count, 1)

    def test_missing_and_corrupted_artifacts_raise_clear_errors(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            missing_path = os.path.join(tmpdir, "does_not_exist.pkl")
            with self.assertRaises(ModelArtifactError):
                load_hybrid_artifact(missing_path)

            empty_path = os.path.join(tmpdir, "empty.pkl")
            with open(empty_path, "wb"):
                pass
            with self.assertRaises(ModelArtifactError):
                load_hybrid_artifact(empty_path)

            corrupt_path = os.path.join(tmpdir, "corrupt.pkl")
            with open(corrupt_path, "wb") as f:
                f.write(b"not-a-valid-pickle")
            with self.assertRaises(ModelArtifactError):
                load_hybrid_artifact(corrupt_path)

            invalid_obj_path = os.path.join(tmpdir, "dict.pkl")
            with open(invalid_obj_path, "wb") as f:
                pickle.dump({"not": "a model"}, f)
            with self.assertRaises(ModelArtifactError):
                load_hybrid_artifact(invalid_obj_path)


class MLPredictionAndExplainabilityParityTests(unittest.TestCase):
    """Exact baseline prediction, utilization, and TreeSHAP attribution parity checks."""

    @classmethod
    def setUpClass(cls):
        cls.registry = ModelRegistry.from_config(
            {
                "FEATURES": FEATURES,
                "TARGET": TestingConfig.TARGET,
                "DATA_PATH": TestingConfig.DATA_PATH,
                "MODEL_PATH": TestingConfig.MODEL_PATH,
                "COMPARISON_CSV": TestingConfig.COMPARISON_CSV,
                "SHAP_CSV": TestingConfig.SHAP_CSV,
            }
        )

    def test_feature_frame_validation_and_ordering(self):
        sample = {f: 1.0 for f in FEATURES}
        df = build_feature_frame(sample)
        self.assertEqual(list(df.columns), list(FEATURES))
        self.assertEqual(df.shape, (1, 9))

        incomplete = {f: 1.0 for f in FEATURES[:-1]}
        with self.assertRaises(DatasetValidationError):
            build_feature_frame(incomplete)

        bad_nan = {**sample, "mean_ndvi": float("nan")}
        with self.assertRaises(DatasetValidationError):
            build_feature_frame(bad_nan)

        with self.assertRaises(PredictionError):
            self.registry.predictor.predict_custom_features(sample, model_key="nonexistent")

    def test_scenario_prediction_regression_baselines(self):
        area_50_acres_k_ha = (50.0 * 0.40468564) / 1000.0
        expected_ananthapur = {
            "hybrid": (82.92198991, 1.67786693),
            "rf": (74.68733986, 1.51124470),
            "xgb": (109.01347351, 2.20580936),
        }
        for model_key, (exp_pred, exp_tonnes) in expected_ananthapur.items():
            out = self.registry.predictor.predict_for_scenario(
                district="Ananthapur",
                area_thousand_ha=area_50_acres_k_ha,
                soil_condition="normal",
                weather_condition="normal",
                model_key=model_key,
            )
            self.assertAlmostEqual(out.predicted_biomass_kg_ha, exp_pred, places=4)
            self.assertAlmostEqual(out.utilization["total_biomass_tonnes"], exp_tonnes, places=4)

        kadapa_out = self.registry.predictor.predict_for_scenario(
            district="Kadapa YSR",
            area_thousand_ha=25.0 / 1000.0,
            soil_condition="irrigated",
            weather_condition="abundant",
            model_key="hybrid",
        )
        self.assertAlmostEqual(kadapa_out.predicted_biomass_kg_ha, 414.50790145, places=4)

    def test_treesha_explainability_parity(self):
        self.assertAlmostEqual(self.registry.explainer.base_value, 323.16400582, places=4)

        out_ananthapur, _ = self.registry.predictor.predict_for_district_year("Ananthapur", 2017)
        self.assertAlmostEqual(out_ananthapur.predicted_biomass_kg_ha, 160.27894698, places=4)
        attributions, narrative = self.registry.explainer.explain_prediction(
            pred=out_ananthapur.predicted_biomass_kg_ha,
            input_df=out_ananthapur.input_frame,
            feature_vals=out_ananthapur.features_used,
            place_name="Ananthapur",
            context_label="2017",
        )
        top3 = [(r["key"], r["impact"]) for r in attributions[:3]]
        self.assertEqual([k for k, _ in top3], ["mean_temperature_C", "mean_relative_humidity_pct", "mean_ndvi"])
        self.assertAlmostEqual(top3[0][1], -71.921667, places=3)
        self.assertAlmostEqual(top3[1][1], -68.724223, places=3)
        self.assertAlmostEqual(top3[2][1], -25.520598, places=3)
        self.assertIn("verdict", narrative)
        self.assertIn("summary", narrative)

        out_chittoor, _ = self.registry.predictor.predict_for_district_year("Chittoor", 2016)
        self.assertAlmostEqual(out_chittoor.predicted_biomass_kg_ha, 169.86916742, places=4)
        chittoor_attr = self.registry.explainer.compute_attributions(
            out_chittoor.input_frame, out_chittoor.features_used
        )
        self.assertEqual(
            [r["key"] for r in chittoor_attr[:3]],
            ["mean_temperature_C", "mean_ndvi", "annual_precipitation_mm"],
        )
        self.assertAlmostEqual(chittoor_attr[0]["impact"], -114.477081, places=3)

    def test_evaluation_metrics_helper(self):
        metrics = compute_regression_metrics([100.0, 200.0], [110.0, 190.0])
        self.assertAlmostEqual(metrics["MAE"], 10.0)
        self.assertAlmostEqual(metrics["RMSE"], 10.0)
        self.assertAlmostEqual(metrics["R2"], 0.96)

    def test_archived_row_vs_district_mean_contexts_and_routes(self):
        # Verify RF, XGB, Hybrid, and TreeSHAP additivity on archived Ananthapur 2017
        for model_key, expected in [
            ("hybrid", 160.27894698),
            ("rf", 148.47085746),
            ("xgb", 201.19046021),
        ]:
            out, archived_row = self.registry.predictor.predict_for_district_year(
                "Ananthapur", 2017, model_key=model_key
            )
            self.assertIsNotNone(archived_row)
            self.assertTrue(out.is_archived)
            self.assertAlmostEqual(out.predicted_biomass_kg_ha, expected, places=5)
            if model_key == "rf":
                shap_rows = self.registry.explainer.compute_attributions(
                    out.input_frame, out.features_used
                )
                shap_sum = sum(r["impact"] for r in shap_rows)
                self.assertAlmostEqual(
                    self.registry.explainer.base_value + shap_sum,
                    out.predicted_biomass_kg_ha,
                    places=5,
                )

        # Verify RF + TreeSHAP additivity on default /predict 18-year district mean
        mean_rf_out = self.registry.predictor.predict_for_scenario(
            district="Ananthapur",
            area_thousand_ha=(50.0 * 0.40468564) / 1000.0,
            soil_condition="normal",
            weather_condition="normal",
            model_key="rf",
        )
        mean_shap_rows = self.registry.explainer.compute_attributions(
            mean_rf_out.input_frame, mean_rf_out.features_used
        )
        self.assertAlmostEqual(
            self.registry.explainer.base_value + sum(r["impact"] for r in mean_shap_rows),
            mean_rf_out.predicted_biomass_kg_ha,
            places=5,
        )

        # Verify distinct contexts render on /predict (82.92) vs /xai (323.2 baseline -> 160.3 pred)
        app = create_app({"TESTING": True})
        client = app.test_client()
        predict_html = client.get("/predict").get_data(as_text=True)
        xai_html = client.get("/xai").get_data(as_text=True)
        self.assertIn("82.92", predict_html)
        self.assertIn("323.2 kg/ha", xai_html)
        self.assertIn("160.3 kg/ha", xai_html)


class OfflineMLPipelineTests(unittest.TestCase):
    """Tests ensuring offline ML modules are import-safe and run cleanly in isolated temp dirs."""

    def test_pipeline_modules_import_without_executing_training(self):
        module_names = [
            "ml_pipeline",
            "ml_pipeline.utilities",
            "ml_pipeline.preprocessing.prepare_dataset",
            "ml_pipeline.training.train_models",
            "ml_pipeline.evaluation.compare_models",
            "ml_pipeline.evaluation.district_validation",
            "ml_pipeline.evaluation.ablation_study",
            "ml_pipeline.analysis.xai_analysis",
            "ml_pipeline.analysis.biomass_utilization_batch",
            "scripts.13_improved_hybrid_model",
            "scripts.14_model_comparison",
            "scripts.15_biomass_utilization",
            "scripts.16_xai_explanation",
        ]
        with patch("sklearn.ensemble.RandomForestRegressor.fit") as rf_fit:
            for name in module_names:
                mod = importlib.import_module(name)
                self.assertIsNotNone(mod)
        rf_fit.assert_not_called()

    def test_isolated_training_and_comparison_execution(self):
        from ml_pipeline.evaluation.compare_models import compare_all_models
        from ml_pipeline.training.train_models import train_improved_hybrid_model

        with tempfile.TemporaryDirectory() as tmpdir:
            models_dir = os.path.join(tmpdir, "models")
            outputs_dir = os.path.join(tmpdir, "outputs")

            model, _, metrics = train_improved_hybrid_model(
                data_path=TestingConfig.DATA_PATH,
                output_dir=models_dir,
                save_artifacts=True,
                save_metadata=True,
                backup_existing=True,
                verbose=False,
            )
            saved_model = os.path.join(models_dir, "hybrid_biomass_model.pkl")
            saved_meta = f"{saved_model}.meta.json"
            self.assertTrue(os.path.exists(saved_model))
            self.assertTrue(os.path.exists(saved_meta))
            self.assertGreater(metrics["R2"], 0.6)

            with open(saved_meta, "r", encoding="utf-8") as meta_handle:
                meta = json.load(meta_handle)
            self.assertEqual(meta["weights"], [0.25, 0.15, 0.6])

            reloaded = load_hybrid_artifact(saved_model)
            self.assertEqual(len(reloaded.metadata.estimators), 3)
            self.assertEqual(reloaded.metadata.feature_names, tuple(FEATURES))

            comp_df = compare_all_models(
                data_path=TestingConfig.DATA_PATH,
                output_dir=outputs_dir,
                save_outputs=True,
                verbose=False,
            )
            self.assertEqual(len(comp_df), 4)
            self.assertTrue(os.path.exists(os.path.join(outputs_dir, "model_comparison_results.csv")))
            self.assertTrue(os.path.exists(os.path.join(outputs_dir, "model_comparison_metrics.png")))


if __name__ == "__main__":
    unittest.main()
