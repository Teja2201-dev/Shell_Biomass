"""Backward-compatible CLI wrapper delegating to ``ml_pipeline.training.train_models``."""

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from ml_pipeline.training.train_models import main, train_improved_hybrid_model

__all__ = ["main", "train_improved_hybrid_model"]

if __name__ == "__main__":
    main()
