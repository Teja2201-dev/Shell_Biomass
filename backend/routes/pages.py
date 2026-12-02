"""
Core overview and benchmark comparison page routes (/, /comparison).
"""

from flask import Blueprint, render_template

from backend.extensions import get_ml_state

pages_bp = Blueprint("pages", __name__)


@pages_bp.route("/")
def home():
    state = get_ml_state()
    return render_template(
        "index.html",
        active_page="home",
        districts=state.districts,
        years=state.years,
    )


@pages_bp.route("/comparison")
def comparison():
    state = get_ml_state()
    return render_template(
        "comparison.html",
        active_page="comparison",
        comparison_records=state.comparison_records,
    )
