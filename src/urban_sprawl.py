"""
urban_sprawl.py
================
Standalone GEE analysis script for the Urban Sprawl module.

Location : Lahore, Pakistan (urban & peri-urban expansion belt)
Index    : NDBI (Normalized Difference Built-up Index)
Baseline : Landsat 8 SR, winter 2013/14
Compare  : Sentinel-2 SR, winter 2023/24

Run standalone from the project root:
    python src/urban_sprawl.py

Output:
    data/urban_sprawl_results.json
"""

import os
import sys
import json

# CRITICAL: allow `from gee_utils import ...` to work when this file is
# executed directly, regardless of the current working directory.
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

# Lahore Urban & Peri-Urban Region Polygon
LAHORE_COORDS = [[74.15, 31.65], [74.55, 31.65], [74.55, 31.35], [74.15, 31.35]]

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "urban_sprawl_results.json")


def process_urban_sprawl():
    """Calculates built-up expansion stats and yearly NDBI trend for Lahore."""
    print("[1/4] Initializing Earth Engine (project: titanium-campus-504419-g8)...")
    if not init_gee():
        raise SystemExit(
            "❌ EE Auth failed. Run `earthengine authenticate` once, or set "
            "GEE_SERVICE_ACCOUNT_FILE, then retry."
        )

    aoi = ee.Geometry.Polygon([LAHORE_COORDS])

    print("[2/4] Processing 2013 (L8) and 2024 (S2) winter composites...")
    img_2013 = get_landsat8_composite(aoi, "2013-10-01", "2014-03-01")
    img_2024 = get_sentinel2_composite(aoi, "2023-10-01", "2024-03-01")

    ndbi_2013 = compute_index(img_2013, "NDBI", "L8")
    ndbi_2024 = compute_index(img_2024, "NDBI", "S2")

    # Threshold: Built-up if NDBI >= 0.0
    built_2013 = ndbi_2013.gte(0.0)
    built_2024 = ndbi_2024.gte(0.0)

    # Urban Sprawl = Built-up in 2024 AND Non-built in 2013
    sprawl_mask = built_2024.And(built_2013.Not())

    print("[3/4] Calculating area statistics...")
    sprawl_km2 = calculate_area_km2(sprawl_mask, aoi, scale=30)
    total_built_2024 = calculate_area_km2(built_2024, aoi, scale=30)

    print("[4/4] Computing 2015-2024 yearly mean NDBI trend...")
    trend_data = get_yearly_index_trend(aoi, "NDBI", 2015, 2024)

    payload = {
        "location": "Lahore, Pakistan",
        "coordinates": LAHORE_COORDS,
        "center": [31.50, 74.35],
        "metric_label": "New Built-up Growth (2013-2024)",
        "metric_value_km2": sprawl_km2,
        "secondary_metric_km2": total_built_2024,
        "trend": trend_data,
        "methodology": {
            "sensor_baseline": "Landsat 8 SR (2013)",
            "sensor_comparison": "Sentinel-2 SR (2024)",
            "index": "Normalized Difference Built-Up Index (NDBI)",
            "built_threshold": "NDBI >= 0.0",
            "date_range": "October - March (Post-monsoon Dry Season)",
        },
    }

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w") as f:
        json.dump(payload, f, indent=2)

    print(f"✅ Urban Sprawl data saved successfully to: {OUTPUT_PATH}")
    print(f"   -> New Built-up Expansion: {sprawl_km2} km²")
    print(f"   -> Total Built-up (2024):  {total_built_2024} km²")


if __name__ == "__main__":
    process_urban_sprawl()
