"""
Media & generated output asset routes (/outputs/<filename>, /figures/<filename>).
"""

import os
from flask import Blueprint, current_app, send_from_directory

media_bp = Blueprint("media", __name__)


@media_bp.route("/outputs/<path:filename>")
def serve_output(filename: str):
    figures_dir = current_app.config["FIGURES_DIR"]
    outputs_dir = current_app.config["OUTPUTS_DIR"]
    if os.path.exists(os.path.join(figures_dir, filename)):
        return send_from_directory(figures_dir, filename)
    return send_from_directory(outputs_dir, filename)


@media_bp.route("/figures/<path:filename>")
def serve_figure(filename: str):
    return send_from_directory(current_app.config["FIGURES_DIR"], filename)
