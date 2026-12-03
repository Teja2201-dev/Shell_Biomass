"""
Reusable input parsing and validation helpers preserving existing route defaults.
"""

from typing import Any, Dict, Optional, Tuple


def parse_float(
    value: Any,
    default: float,
    min_value: Optional[float] = None,
    max_value: Optional[float] = None,
) -> float:
    """Convert value to float with fallback default and optional bounds clamping."""
    if value is None or value == "":
        parsed = default
    else:
        try:
            parsed = float(value)
        except (ValueError, TypeError):
            parsed = default

    if min_value is not None:
        parsed = max(min_value, parsed)
    if max_value is not None:
        parsed = min(max_value, parsed)
    return parsed


def parse_int(
    value: Any,
    default: int,
    min_value: Optional[int] = None,
    max_value: Optional[int] = None,
) -> int:
    """Convert value to int with fallback default and optional bounds clamping."""
    if value is None or value == "":
        parsed = default
    else:
        try:
            parsed = int(value)
        except (ValueError, TypeError):
            parsed = default

    if min_value is not None:
        parsed = max(min_value, parsed)
    if max_value is not None:
        parsed = min(max_value, parsed)
    return parsed


def validate_predict_params(source: Dict[str, Any]) -> Tuple[str, float, str, str, str, str]:
    """Extract and normalize prediction parameters from POST form or GET query args."""
    custom_place = source.get("place", "Ananthapur") or "Ananthapur"
    land_area_val = parse_float(source.get("area", 50.0), 50.0)
    land_area_unit = source.get("unit", "acres") or "acres"
    soil_type = source.get("soil_condition", "normal") or "normal"
    weather_type = source.get("weather_condition", "normal") or "normal"
    selected_model_key = source.get("model", "hybrid") or "hybrid"
    return (
        custom_place,
        land_area_val,
        land_area_unit,
        soil_type,
        weather_type,
        selected_model_key,
    )


REQUIRED_DEAL_FIELDS = (
    "origin_district",
    "factory_id",
    "name",
    "category",
    "distance_km",
    "raw_wastage_tonnes",
    "product_offered",
    "product_quantity_tonnes",
    "buying_price_per_tonne_inr",
    "transport_cost_inr",
    "processing_cost_inr",
    "gross_revenue_inr",
    "producer_net_profit_inr",
    "factory_total_benefit_inr",
    "co2_avoided_tonnes",
)


def validate_confirm_deal_payload(payload: Optional[Dict[str, Any]]) -> Tuple[bool, Optional[str]]:
    """Verify confirm_deal JSON/form payload contains required deal fields."""
    if not payload or not isinstance(payload, dict):
        return False, "Missing deal payload."
    missing = [field for field in REQUIRED_DEAL_FIELDS if field not in payload]
    if missing:
        return False, f"Missing required deal fields: {', '.join(missing)}"
    return True, None
