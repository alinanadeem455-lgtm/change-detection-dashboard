"""
glacier_retreat.py
===================
Standalone GEE analysis script for the Glacier Retreat module.

Location : Baltoro Glacier, Karakoram, Pakistan
Index    : NDSI (Normalized Difference Snow Index)
Baseline : Landsat 8 SR, late-summer melt minimum 2013
Compare  : Sentinel-2 SR, late-summer melt minimum 2024

Note on the "Karakoram Anomaly": unlike most Himalayan glaciers, many
Karakoram glaciers (including parts of the Baltoro system) have shown
stable or even advancing mass balance in recent decades despite regional
warming -- a phenomenon attributed to increased winter snowfall, a
westerlies-dominated moisture regime, and debris-cover effects that
insulate lower ablation zones. This script's output is annotated with
this caveat so viewers do not over-interpret local ice gain/loss as
representative of global glacier trends.

Run standalone from the project root:
    python src/glacier_retreat.py

Output:
    data/glacier_retreat_results.json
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

# Baltoro Glacier, Karakoram AOI
BALTORO_COORDS = [[75.80, 35.85], [76.50, 35.85], [76.50, 35.50], [75.80, 35.50]]

OUTPUT_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "glacier_retreat_results.json")


def process_glacier_retreat():
    """Calculates glacier snow/ice extent change and yearly NDSI trend for Baltoro Glacier."""
    print("[1/4] Initializing Earth Engine (project: titanium-campus-504419-g8)...")
    if not init_gee():
        raise SystemExit(
            "❌ EE Auth failed. Run `earthengine authenticate` once, or set "
            "GEE_SERVICE_ACCOUNT_FILE, then retry."
        )

    aoi = ee.Geometry.Polygon([BALTORO_COORDS])

    print("[2/4] Processing 2013 (L8) and 2024 (S2) late-summer composites...")
    img_2013 = get_landsat8_composite(aoi, "2013-08-01", "2013-09-30")
    img_2024 = get_sentinel2_composite(aoi, "2024-08-01", "2024-09-30")

    ndsi_2013 = compute_index(img_2013, "NDSI", "L8")
    ndsi_2024 = compute_index(img_2024, "NDSI", "S2")

    # Threshold: Glacier/Snow cover if NDSI >= 0.40
    ice_2013 = ndsi_2013.gte(0.40)
    ice_2024 = ndsi_2024.gte(0.40)

    # Glacier Loss = Ice in 2013 AND No Ice in 2024
    ice_loss_mask = ice_2013.And(ice_2024.Not())
    ice_gain_mask = ice_2013.Not().And(ice_2024)

    print("[3/4] Calculating area statistics...")
    loss_km2 = calculate_area_km2(ice_loss_mask, aoi, scale=30)
    gain_km2 = calculate_area_km2(ice_gain_mask, aoi, scale=30)

    print("[4/4] Computing 2015-2024 yearly mean NDSI trend...")
    trend_data = get_yearly_index_trend(aoi, "NDSI", 2015, 2024)

    payload = {
        "location": "Baltoro Glacier, Karakoram, Pakistan",
        "coordinates": BALTORO_COORDS,
        "center": [35.675, 76.15],
        "metric_label": "Glacial Extent Change (2013-2024)",
        "metric_value_km2": loss_km2,
        "secondary_metric_km2": gain_km2,
        "trend": trend_data,
        "methodology": {
            "sensor_baseline": "Landsat 8 SR (2013)",
            "sensor_comparison": "Sentinel-2 SR (2024)",
            "index": "Normalized Difference Snow Index (NDSI)",
            "ice_threshold": "NDSI >= 0.40",
            "date_range": "August 1 - September 30 (Late Summer Minimum)",
            "scientific_note": (
                "The Karakoram region exhibits the 'Karakoram Anomaly': many "
                "glaciers here display stable or even surging mass balances "
                "despite global warming trends, likely due to increased "
                "winter snowfall from westerly disturbances and insulating "
                "debris cover on ablation zones. Local ice gain/loss figures "
                "in this module should not be generalized to global glacier "
                "trends."
            ),
        },
    }

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w") as f:
        json.dump(payload, f, indent=2)

    print(f"✅ Glacier Retreat data saved successfully to: {OUTPUT_PATH}")
    print(f"   -> Glacier Loss:    {loss_km2} km²")
    print(f"   -> Glacier Advance: {gain_km2} km²")


if __name__ == "__main__":
    process_glacier_retreat()
