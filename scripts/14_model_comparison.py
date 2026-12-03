"""Backward-compatible CLI wrapper delegating to ``ml_pipeline.evaluation.compare_models``."""

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _path in (
    os.path.join(PROJECT_ROOT, "03_ML_PIPELINE"),
    os.path.join(PROJECT_ROOT, "02_BACKEND"),
    PROJECT_ROOT,
):
    if _path not in sys.path:
        sys.path.insert(0, _path)

from ml_pipeline.evaluation.compare_models import compare_all_models, main

__all__ = ["compare_all_models", "main"]

if __name__ == "__main__":
    main()
