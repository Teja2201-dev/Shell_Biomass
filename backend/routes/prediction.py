"""
Custom farm land biomass estimation route (/predict).
"""

from flask import Blueprint, current_app, render_template, request

from backend.extensions import get_ml_state
from backend.services.industry_matching import match_industries_for_biomass
from backend.utils.validators import validate_predict_params

prediction_bp = Blueprint("prediction", __name__)


@prediction_bp.route("/predict", methods=["GET", "POST"])
def predict():
    state = get_ml_state()
    features = current_app.config["FEATURES"]
    feature_names = current_app.config["FEATURE_NAMES"]

    source = request.form if request.method == "POST" else request.args
    (
        custom_place,
        land_area_val,
        land_area_unit,
        soil_type,
        weather_type,
        selected_model_key,
    ) = validate_predict_params(source)

    if land_area_unit == "acres":
        effective_area_ha = land_area_val * 0.40468564
    else:
        effective_area_ha = land_area_val

    area_in_thousand_ha = effective_area_ha / 1000.0
    result = state.predictor.predict_for_scenario(
        district=custom_place,
        area_thousand_ha=area_in_thousand_ha,
        soil_condition=soil_type,
        weather_condition=weather_type,
        model_key=selected_model_key,
    )
    prediction = result.predicted_biomass_kg_ha
    util_data = result.utilization
    base_feats = result.features_used

    industry_matches = match_industries_for_biomass(
        origin_district=custom_place,
        raw_wastage_tonnes=util_data["total_biomass_tonnes"],
        max_radius_km=300.0,
    )

    shap_attribution, narrative = state.explainer_service.explain_prediction(
        pred=prediction,
        input_df=result.input_frame,
        feature_vals=base_feats,
        place_name=custom_place,
        context_label="Custom Land Forecast",
    )
    row_features = {
        feature_names[f]: round(float(base_feats[f]), 2) for f in features
    }

    return render_template(
        "predict.html",
        active_page="predict",
        districts=state.districts,
        models=[(k, v[0]) for k, v in state.available_models.items()],
        selected_model=selected_model_key,
        custom_place=custom_place,
        land_area_val=land_area_val,
        land_area_unit=land_area_unit,
        soil_type=soil_type,
        weather_type=weather_type,
        effective_area_ha=effective_area_ha,
        prediction=prediction,
        util_data=util_data,
        row_features=row_features,
        shap_attribution=shap_attribution,
        shap_base_val=state.shap_base_val,
        narrative=narrative,
        industry_matches=industry_matches,
    )
