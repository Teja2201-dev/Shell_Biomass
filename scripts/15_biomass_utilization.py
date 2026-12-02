"""Backward-compatible CLI wrapper delegating to ``ml_pipeline.analysis.biomass_utilization_batch``."""

import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from backend.services.biomass_utilization import calculate_utilization
from ml_pipeline.analysis.biomass_utilization_batch import compute_all_district_utilization, main

__all__ = ["calculate_utilization", "compute_all_district_utilization", "main"]

if __name__ == "__main__":
    main()
