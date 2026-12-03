"""
Centralized HTTP error handlers returning JSON for /api/* routes and HTML templates for web pages.
"""

from flask import jsonify, render_template, request


def _wants_json_response() -> bool:
    if request.path.startswith("/api/"):
        return True
    best = request.accept_mimetypes.best_match(["application/json", "text/html"])
    return (
        best == "application/json"
        and request.accept_mimetypes[best] > request.accept_mimetypes["text/html"]
    )


def register_error_handlers(app) -> None:
    """Attach 400, 404, 405, and 500 error handlers to the Flask app."""

    @app.errorhandler(400)
    def bad_request(error):
        description = getattr(error, "description", "Bad request.")
        app.logger.warning("400 Bad Request on %s: %s", request.path, description)
        if _wants_json_response():
            return jsonify({"error": description}), 400
        return render_template("404.html", active_page="400"), 400

    @app.errorhandler(404)
    def page_not_found(error):
        if _wants_json_response():
            return jsonify({"error": "Resource not found."}), 404
        return render_template("404.html", active_page="404"), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        app.logger.warning("405 Method Not Allowed: %s %s", request.method, request.path)
        if _wants_json_response():
            return jsonify({"error": f"Method {request.method} not allowed."}), 405
        return render_template("404.html", active_page="405"), 405

    @app.errorhandler(500)
    def server_error(error):
        app.logger.exception("500 Internal Server Error on %s: %s", request.path, error)
        if _wants_json_response():
            return jsonify({"error": "Internal server error."}), 500
        return render_template("500.html", active_page="500"), 500
