"""
Relational SQLite Database Explorer route (/database).
"""

from flask import Blueprint, current_app, render_template, request

from backend.database.services import DatabaseService
from backend.utils.validators import parse_int

database_bp = Blueprint("database", __name__)


@database_bp.route("/database", methods=["GET", "POST"])
def database_explorer():
    db_path = current_app.config.get("DATABASE_PATH")
    service = DatabaseService(db_path=db_path)

    selected_table = request.values.get("table", "biomass_observations")
    limit = parse_int(request.values.get("limit", 50), 50, min_value=1, max_value=1000)
    search = request.values.get("search", "").strip()

    db_stats = service.get_statistics()
    table_names = [t["table_name"] for t in db_stats["table_stats"]]
    if selected_table not in table_names:
        selected_table = "biomass_observations"

    search_term = search if search else None
    rows = service.query_table(
        selected_table,
        limit=limit,
        search=search_term,
        strict_table=False,
    )
    matching_count = (
        service.count_rows(selected_table, search=search_term, strict_table=False)
        if search_term
        else None
    )
    current_table_info = next(
        (t for t in db_stats["table_stats"] if t["table_name"] == selected_table),
        None,
    )

    return render_template(
        "database.html",
        active_page="database",
        db_stats=db_stats,
        selected_table=selected_table,
        current_table_info=current_table_info,
        rows=rows,
        matching_count=matching_count,
        limit=limit,
        search=search,
    )
