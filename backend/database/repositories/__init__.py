"""
Repository layer for domain-separated parameterized data access.
"""

from backend.database.repositories.benchmark_repository import BenchmarkRepository
from backend.database.repositories.biomass_repository import BiomassRepository
from backend.database.repositories.deal_repository import DealRepository
from backend.database.repositories.generic_repository import BaseRepository, GenericRepository
from backend.database.repositories.industry_repository import IndustryRepository

__all__ = [
    "BaseRepository",
    "BenchmarkRepository",
    "BiomassRepository",
    "DealRepository",
    "GenericRepository",
    "IndustryRepository",
]
