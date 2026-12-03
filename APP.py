#!/usr/bin/env python3
"""
Main Application Entry Point for Groundnut Shell Biomass AI System.
Launches the Flask web application, serving interactive dashboards, predictions,
XAI visualizer, industry marketplace, and relational database explorer.
"""

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
BACKEND_ROOT = os.path.join(PROJECT_ROOT, "02_BACKEND")
for _path in (BACKEND_ROOT, PROJECT_ROOT):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from backend.app import app

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    host = os.environ.get("HOST", "127.0.0.1")
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    print("=" * 70)
    print(" AI-BASED POST-HARVEST GROUNDNUT SHELL BIOMASS ESTIMATION SYSTEM")
    print(f" Web Application Server running at: http://{host}:{port}")
    print("=" * 70)
    app.run(host=host, port=port, debug=debug)
