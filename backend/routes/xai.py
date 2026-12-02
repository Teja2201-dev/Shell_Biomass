"""
Explainable AI (TreeSHAP) route (/xai).
"""

from flask import Blueprint, render_template, request

from backend.extensions import get_ml_state
from backend.utils.validators import parse_int

xai_bp = Blueprint("xai", __name__)


@xai_bp.route("/xai", methods=["GET", "POST"])
def xai():
    state = get_ml_state()

    selected_district = "Ananthapur"
    selected_year = 2017

    if request.method == "POST":
        selected_district = request.form.get("district", "Ananthapur") or "Ananthapur"
        selected_year = parse_int(request.form.get("year", 2017), 2017)

    result, _ = state.predictor.predict_for_district_year(
        district=selected_district,
        year=selected_year,
        model_key="hybrid",
    )
    predicted_val = result.predicted_biomass_kg_ha
    local_shap_records, narrative = state.explainer_service.explain_prediction(
        pred=predicted_val,
        input_df=result.input_frame,
        feature_vals=result.features_used,
        place_name=selected_district,
        context_label=str(selected_year),
    )

    return render_template(
        "xai.html",
        active_page="xai",
        districts=state.districts,
        years=state.years,
        selected_district=selected_district,
        selected_year=selected_year,
        base_val=state.shap_base_val,
        predicted_val=predicted_val,
        local_shap_records=local_shap_records,
        global_shap_records=state.global_shap_records,
        narrative=narrative,
    )
