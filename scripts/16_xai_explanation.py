"""Backward-compatible CLI wrapper delegating to ``ml_pipeline.analysis.xai_analysis``."""

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ml_pipeline.analysis.xai_analysis import main, run_xai_analysis

__all__ = ["main", "run_xai_analysis"]

if __name__ == "__main__":
    main()
