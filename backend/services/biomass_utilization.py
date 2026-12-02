"""
Bioenergy and industrial product utilization conversion calculator.

Offline district-wide batch reporting resides in
``ml_pipeline.analysis.biomass_utilization_batch``.
"""

from __future__ import annotations

from typing import Dict

CALORIFIC_VALUE_MJ_KG = 17.5
BRIQUETTE_YIELD_RATE = 0.85
BIOCHAR_YIELD_RATE = 0.35
POWER_PLANT_EFFICIENCY = 0.28
GJ_TO_MWH = 1 / 3.6
COAL_DISPLACEMENT_RATIO = 0.72
CO2_AVOIDED_PER_TONNE_COAL = 2.42


def calculate_utilization(
    shell_biomass_kg_ha: float, area_thousand_ha: float
) -> Dict[str, float]:
    """Convert predicted shell biomass yield (kg/ha) and area (1000 ha) into bioenergy metrics."""
    area_ha = area_thousand_ha * 1000.0
    total_biomass_kg = shell_biomass_kg_ha * area_ha
    total_biomass_tonnes = total_biomass_kg / 1000.0

    briquettes_tonnes = total_biomass_tonnes * BRIQUETTE_YIELD_RATE
    thermal_energy_gj = (total_biomass_kg * CALORIFIC_VALUE_MJ_KG) / 1000.0
    electricity_mwh = thermal_energy_gj * POWER_PLANT_EFFICIENCY * GJ_TO_MWH
    biochar_tonnes = total_biomass_tonnes * BIOCHAR_YIELD_RATE
    coal_displaced_tonnes = total_biomass_tonnes * COAL_DISPLACEMENT_RATIO
    co2_avoided_tonnes = coal_displaced_tonnes * CO2_AVOIDED_PER_TONNE_COAL

    return {
        "area_ha": area_ha,
        "total_biomass_kg": total_biomass_kg,
        "total_biomass_tonnes": total_biomass_tonnes,
        "briquettes_tonnes": briquettes_tonnes,
        "thermal_energy_gj": thermal_energy_gj,
        "electricity_mwh": electricity_mwh,
        "biochar_tonnes": biochar_tonnes,
        "coal_displaced_tonnes": coal_displaced_tonnes,
        "co2_avoided_tonnes": co2_avoided_tonnes,
    }
