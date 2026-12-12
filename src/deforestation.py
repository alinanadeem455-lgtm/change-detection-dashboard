"""
deforestation.py
=================
Standalone GEE analysis script for the Deforestation module.

Location : Rondônia, Brazil (canopy loss along the BR-364 highway corridor)
Index    : NDVI (Normalized Difference Vegetation Index)
Baseline : Landsat 8 SR, dry season 2013
Compare  : Sentinel-2 SR, dry season 2024

Run standalone from the project root:
    python src/deforestation.py

Output:
    data/deforestation_results.json
"""

import os
import sys
import json

# ---------------------------------------------------------------------------
# CRITICAL: allow `from gee_utils import ...` to work when this file is
# executed directly (e.g. `python src/deforestation.py`) regardless of the
# current working directory.
# ---------------------------------------------------------------------------
sys.path.append(os.path.abspath(os.path.dirname(__file__)))

import ee  # noqa: E402
from gee_utils import (  # noqa: E402
    init_gee,
    get_landsat8_composite,
    get_sentinel2_composite,
    compute_index,
    calculate_area_km2,
    get_yearly_index_trend,
)

# Rondônia, Brazil AOI (Deforestation hotspot along BR-364 Highway)
RONDONIA_COORDS = [[-63.20, -10.10], [-62.70, -10.10], [-62.70, -10.60], [-63.20, -10.60]]

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "deforestation_results.json")


def process_deforestation():
    """Calculates deforestation stats and yearly NDVI trend for Rondônia."""
    print("[1/4] Initializing Earth Engine (project: eishalnadeem8-org)...")
    if not init_gee():
        raise SystemExit(
            "❌ EE Auth failed. Run `earthengine authenticate` once, or set "
            "GEE_SERVICE_ACCOUNT_FILE, then retry."
        )

    aoi = ee.Geometry.Polygon([RONDONIA_COORDS])

    print("[2/4] Processing 2013 (L8) and 2024 (S2) dry-season composites...")
    img_2013 = get_landsat8_composite(aoi, "2013-06-01", "2013-10-01")
    img_2024 = get_sentinel2_composite(aoi, "2024-06-01", "2024-10-01")

    ndvi_2013 = compute_index(img_2013, "NDVI", "L8")
    ndvi_2024 = compute_index(img_2024, "NDVI", "S2")

    # Threshold: Forest if NDVI >= 0.65
    forest_2013 = ndvi_2013.gte(0.65)
    forest_2024 = ndvi_2024.gte(0.65)

    # Deforestation = Forest in 2013 AND Non-forest in 2024
    deforested_mask = forest_2013.And(forest_2024.Not())
    reforestation_mask = forest_2013.Not().And(forest_2024)

    print("[3/4] Calculating area statistics...")
    loss_km2 = calculate_area_km2(deforested_mask, aoi, scale=30)
    gain_km2 = calculate_area_km2(reforestation_mask, aoi, scale=30)

    print("[4/4] Computing 2015-2024 yearly mean NDVI trend...")
    trend_data = get_yearly_index_trend(aoi, "NDVI", 2015, 2024)

    payload = {
        "location": "Rondônia, Brazil",
        "coordinates": RONDONIA_COORDS,
        "center": [-10.35, -62.95],
        "metric_label": "Forest Loss (2013-2024)",
        "metric_value_km2": loss_km2,
        "secondary_metric_km2": gain_km2,
        "trend": trend_data,
        "methodology": {
            "sensor_baseline": "Landsat 8 SR (2013)",
            "sensor_comparison": "Sentinel-2 SR (2024)",
            "index": "Normalized Difference Vegetation Index (NDVI)",
            "forest_threshold": "NDVI >= 0.65",
            "date_range": "June 1 - October 1 (Dry Season)",
        },
    }

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w") as f:
        json.dump(payload, f, indent=2)

    print(f"✅ Deforestation data saved successfully to: {OUTPUT_PATH}")
    print(f"   -> Total Forest Loss: {loss_km2} km²")
    print(f"   -> Regrowth / Gain:   {gain_km2} km²")


if __name__ == "__main__":
    process_deforestation()
