"""
Historical district archive & secular climatological search route (/historical).
"""

from flask import Blueprint, current_app, render_template, request

from backend.extensions import get_ml_state
from backend.utils.helpers import build_historical_records
from backend.utils.validators import parse_int

historical_bp = Blueprint("historical", __name__)


@historical_bp.route("/historical", methods=["GET", "POST"])
def historical():
    state = get_ml_state()
    features = current_app.config["FEATURES"]
    feature_names = current_app.config["FEATURE_NAMES"]
    target = current_app.config["TARGET"]

    selected_district = (
        request.form.get("district")
        or request.args.get("district")
        or (state.districts[0] if state.districts else "Ananthapur")
    )
    year_input = request.form.get("year") or request.args.get("year")
    default_year = state.years[0] if state.years else 2017
    selected_year = parse_int(year_input, default_year)

    selected_model_key = (
        request.form.get("model") or request.args.get("model") or "hybrid"
    )

    result, archived_row = state.predictor.predict_for_district_year(
        district=selected_district,
        year=selected_year,
        model_key=selected_model_key,
    )
    is_archived_record = result.is_archived
    prediction = result.predicted_biomass_kg_ha
    util_data = result.utilization
    actual_shell_biomass = (
        float(archived_row[target]) if is_archived_record and archived_row is not None else None
    )
    row_features = {
        feature_names[feat]: round(float(result.features_used[feat]), 2)
        for feat in features
    }

    all_historical_records = build_historical_records(state.df, target)

    return render_template(
        "historical.html",
        active_page="historical",
        districts=state.districts,
        years=state.years,
        models=[(k, v[0]) for k, v in state.available_models.items()],
        selected_model=selected_model_key,
        selected_district=selected_district,
        selected_year=selected_year,
        prediction=prediction,
        actual_shell_biomass=actual_shell_biomass,
        is_archived_record=is_archived_record,
        util_data=util_data,
        row_features=row_features,
        historical_records=all_historical_records,
    )
