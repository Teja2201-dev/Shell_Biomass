"""Backward-compatible CLI wrapper delegating to ``ml_pipeline.evaluation.compare_models``."""

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ml_pipeline.evaluation.compare_models import compare_all_models, main

__all__ = ["compare_all_models", "main"]

if __name__ == "__main__":
    main()
