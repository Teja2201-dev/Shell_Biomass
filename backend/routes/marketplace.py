"""
Circular Economy Marketplace & Industrial Off-Taker API routes.
Preserves /marketplace, /api/match_industries, /api/calculate_deal, and /api/confirm_deal.
"""

from flask import Blueprint, abort, current_app, jsonify, render_template, request

from backend.database.config import DatabaseValidationError
from backend.database.services import DatabaseService
from backend.extensions import get_ml_state
from backend.services.industry_matching import (
    PRODUCT_SPECS,
    calculate_company_deal,
    match_industries_for_biomass,
)
from backend.utils.validators import parse_float, validate_confirm_deal_payload

marketplace_bp = Blueprint("marketplace", __name__)


@marketplace_bp.route("/marketplace", methods=["GET", "POST"])
def marketplace():
    state = get_ml_state()

    selected_district = request.values.get("district", "Ananthapur")
    biomass_tonnes = parse_float(request.values.get("biomass_tonnes", 100.0), 100.0)
    selected_product = request.values.get("product", "all")
    max_radius = parse_float(request.values.get("radius", 250.0), 250.0)
    selected_factory_id = request.values.get("factory_id", "")

    match_results = match_industries_for_biomass(
        origin_district=selected_district,
        raw_wastage_tonnes=biomass_tonnes,
        max_radius_km=max_radius,
        product_preference=selected_product,
    )

    selected_factory = None
    if selected_factory_id:
        selected_factory = next(
            (
                f
                for f in match_results["matched_factories"]
                if f["factory_id"] == selected_factory_id
            ),
            None,
        )
    if not selected_factory and match_results["matched_factories"]:
        selected_factory = match_results["matched_factories"][0]

    return render_template(
        "marketplace.html",
        active_page="marketplace",
        districts=state.districts,
        selected_district=selected_district,
        biomass_tonnes=biomass_tonnes,
        selected_product=selected_product,
        max_radius=max_radius,
        match_results=match_results,
        selected_factory=selected_factory,
        product_specs=PRODUCT_SPECS,
    )


@marketplace_bp.route("/api/match_industries")
def api_match_industries():
    district = request.args.get("district", "Ananthapur")
    biomass = parse_float(request.args.get("biomass", 50.0), 50.0)
    radius = parse_float(request.args.get("radius", 250.0), 250.0)
    product = request.args.get("product", "all")
    return match_industries_for_biomass(district, biomass, radius, product)


@marketplace_bp.route("/api/calculate_deal")
def api_calculate_deal():
    district = request.args.get("district", "Ananthapur")
    factory_id = request.args.get("factory_id", "")
    biomass = parse_float(request.args.get("biomass", 100.0), 100.0)
    product = request.args.get("product", "all")
    deal = calculate_company_deal(district, factory_id, biomass, product)
    if not deal:
        return {"error": "Factory not found"}, 404
    return deal


@marketplace_bp.route("/api/confirm_deal", methods=["POST"])
def api_confirm_deal():
    raw_json = request.get_json(silent=True)
    payload = raw_json if raw_json is not None else dict(request.form)
    is_valid, err_msg = validate_confirm_deal_payload(payload)
    if not is_valid:
        abort(400, description=err_msg)

    db_path = current_app.config.get("DATABASE_PATH")
    try:
        deal_ref = DatabaseService(db_path=db_path).save_deal(dict(payload))
    except DatabaseValidationError as exc:
        abort(400, description=str(exc))
    return jsonify(
        {
            "status": "success",
            "deal_reference": deal_ref,
            "message": f"Deal confirmed and stored in SQLite database under reference {deal_ref}.",
        }
    )
