"""
WSGI Application Instance and CLI Runner for Groundnut Shell Biomass System.
Exposes ``create_app`` and ``app`` for Gunicorn, test suites, and local launch.
"""

import os
import sys

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from backend import create_app

app = create_app()


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5001))
    host = os.environ.get("HOST", "0.0.0.0")
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    print("\n=======================================================")
    print("  Starting Flask Web Application")
    print(f"  > Localhost (this device):   http://127.0.0.1:{port}")
    print(f"  > Network (host binding):    http://{host}:{port}")
    print("=======================================================\n")
    app.run(debug=debug, host=host, port=port)
