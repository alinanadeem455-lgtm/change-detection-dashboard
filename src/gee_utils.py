"""
gee_utils.py
================
Shared Google Earth Engine (GEE) utility layer for the Global Environmental
Change Detection Dashboard.

Responsibilities
-----------------
1. Authentication / session initialization against the Cloud Project
   ``titanium-campus-504419-g8``.
2. Cloud / cloud-shadow masking (QA bit-masking) for Landsat 8 Collection 2
   Surface Reflectance and Sentinel-2 Surface Reflectance (Harmonized).
3. Building cloud-masked, scaled median composites for a given AOI + date
   range.
4. Spectral index computation (NDVI, NDBI, NDSI) that is sensor-aware
   (Landsat 8 vs Sentinel-2 band naming differs).
5. Area calculation (km²) for boolean change masks.
6. Multi-year trend extraction (mean index value per year) for the
   10-year Plotly trend charts.

This module is designed to be imported both by the standalone `src/*.py`
scripts (run from the terminal to (re)generate cached JSON in `data/`) and
indirectly referenced by the Streamlit pages (for the *live* optional
ee_tile_layer overlay only -- the pages never call GEE synchronously for
heavy computation, they just read the cached JSON).
"""

from __future__ import annotations

import os
import datetime

# ----------------------------------------------------------------------------
# Google Earth Engine Cloud Project configuration
# ----------------------------------------------------------------------------
GEE_PROJECT_ID = os.environ.get("GEE_PROJECT_ID", "titanium-campus-504419-g8")

_EE_INITIALIZED = False


def init_gee() -> bool:
    """
    Initializes the Earth Engine session against the configured Cloud
    Project. Safe to call multiple times (idempotent) and safe to call from
    a Streamlit page -- it will never raise, only return True/False so the
    caller can gracefully fall back to a boundary-only Folium map when no
    EE session/credentials are available in the current environment.

    Auth resolution order:
      1. Already initialized in this process -> return True immediately.
      2. Service account key file referenced via the
         ``GEE_SERVICE_ACCOUNT_FILE`` environment variable (best for
         servers / CI where no interactive browser is available).
      3. Previously persisted user credentials
         (``earthengine authenticate`` run once from the terminal).
      4. Interactive ``ee.Authenticate()`` flow (only works in a local
         VS Code / Jupyter context with a browser available).
    """
    global _EE_INITIALIZED
    if _EE_INITIALIZED:
        return True

    try:
        import ee
    except ImportError:
        return False

    # 1) Service-account (headless) authentication
    service_account_file = os.environ.get("GEE_SERVICE_ACCOUNT_FILE")
    if service_account_file and os.path.exists(service_account_file):
        try:
            credentials = ee.ServiceAccountCredentials(None, service_account_file)
            ee.Initialize(credentials, project=GEE_PROJECT_ID)
            _EE_INITIALIZED = True
            return True
        except Exception as exc:  # noqa: BLE001
            print(f"[gee_utils] Service-account init failed: {exc}")

    # 2) Persisted user credentials (from `earthengine authenticate`)
    try:
        ee.Initialize(project=GEE_PROJECT_ID)
        _EE_INITIALIZED = True
        return True
    except Exception:
        pass

    # 3) Interactive fallback (local terminal only)
    try:
        ee.Authenticate()
        ee.Initialize(project=GEE_PROJECT_ID)
        _EE_INITIALIZED = True
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"[gee_utils] GEE initialization failed: {exc}")
        return False


# ----------------------------------------------------------------------------
# Cloud / QA masking
# ----------------------------------------------------------------------------
def _mask_landsat8_sr(image):
    """QA_PIXEL bit-mask for Landsat 8/9 Collection 2 Level-2 SR.

    Bit 3 = Cloud, Bit 4 = Cloud Shadow. Also rescales the optical
    SR_B* bands to true surface reflectance (0-1) using the official
    Collection 2 scale/offset factors and keeps ST_B10 out of scope
    (not needed for our indices).
    """
    import ee

    qa = image.select("QA_PIXEL")
    cloud_bit = 1 << 3
    shadow_bit = 1 << 4
    dilated_cloud_bit = 1 << 1
    cirrus_bit = 1 << 2

    mask = (
        qa.bitwiseAnd(cloud_bit).eq(0)
        .And(qa.bitwiseAnd(shadow_bit).eq(0))
        .And(qa.bitwiseAnd(dilated_cloud_bit).eq(0))
        .And(qa.bitwiseAnd(cirrus_bit).eq(0))
    )

    optical_bands = image.select("SR_B.").multiply(0.0000275).add(-0.2)

    return image.addBands(optical_bands, None, True).updateMask(mask)


def _mask_sentinel2_sr(image):
    """QA60 bit-mask for Sentinel-2 Surface Reflectance (Harmonized).

    Bit 10 = Opaque clouds, Bit 11 = Cirrus clouds. Rescales reflectance
    bands (stored as 0-10000 integers) to 0-1.
    """
    import ee

    qa = image.select("QA60")
    cloud_bit = 1 << 10
    cirrus_bit = 1 << 11
    mask = qa.bitwiseAnd(cloud_bit).eq(0).And(qa.bitwiseAnd(cirrus_bit).eq(0))

    scaled = image.select(
        ["B2", "B3", "B4", "B5", "B6", "B7", "B8", "B8A", "B11", "B12"]
    ).divide(10000)

    return image.addBands(scaled, None, True).updateMask(mask)


# ----------------------------------------------------------------------------
# Composite builders
# ----------------------------------------------------------------------------
def get_landsat8_composite(aoi, start_date: str, end_date: str):
    """Cloud-masked, scaled median composite from Landsat 8 Collection 2 SR."""
    import ee

    collection = (
        ee.ImageCollection("LANDSAT/LC08/C02/T1_L2")
        .filterBounds(aoi)
        .filterDate(start_date, end_date)
        .filter(ee.Filter.lt("CLOUD_COVER", 60))
        .map(_mask_landsat8_sr)
    )
    return collection.median().clip(aoi)


def get_sentinel2_composite(aoi, start_date: str, end_date: str):
    """Cloud-masked, scaled median composite from Sentinel-2 SR (Harmonized)."""
    import ee

    collection = (
        ee.ImageCollection("COPERNICUS/S2_SR_HARMONIZED")
        .filterBounds(aoi)
        .filterDate(start_date, end_date)
        .filter(ee.Filter.lt("CLOUDY_PIXEL_PERCENTAGE", 60))
        .map(_mask_sentinel2_sr)
    )
    return collection.median().clip(aoi)


# ----------------------------------------------------------------------------
# Spectral index computation (sensor-aware band mapping)
# ----------------------------------------------------------------------------
_BAND_MAP = {
    "L8": {"BLUE": "SR_B2", "GREEN": "SR_B3", "RED": "SR_B4", "NIR": "SR_B5", "SWIR1": "SR_B6", "SWIR2": "SR_B7"},
    "S2": {"BLUE": "B2", "GREEN": "B3", "RED": "B4", "NIR": "B8", "SWIR1": "B11", "SWIR2": "B12"},
}


def compute_index(image, index_name: str, sensor: str):
    """
    Computes a normalized-difference spectral index for the given sensor.

    Parameters
    ----------
    image : ee.Image
        A scaled surface-reflectance composite (see `get_*_composite`).
    index_name : str
        One of "NDVI", "NDBI", "NDSI".
    sensor : str
        One of "L8" (Landsat 8) or "S2" (Sentinel-2).

    Returns
    -------
    ee.Image
        Single-band image named after `index_name`.
    """
    bands = _BAND_MAP[sensor]

    if index_name == "NDVI":
        # (NIR - RED) / (NIR + RED)
        return image.normalizedDifference([bands["NIR"], bands["RED"]]).rename("NDVI")

    if index_name == "NDBI":
        # (SWIR1 - NIR) / (SWIR1 + NIR)
        return image.normalizedDifference([bands["SWIR1"], bands["NIR"]]).rename("NDBI")

    if index_name == "NDSI":
        # (GREEN - SWIR1) / (GREEN + SWIR1)
        return image.normalizedDifference([bands["GREEN"], bands["SWIR1"]]).rename("NDSI")

    raise ValueError(f"Unsupported index_name: {index_name}")


# ----------------------------------------------------------------------------
# Area calculation
# ----------------------------------------------------------------------------
def calculate_area_km2(mask_image, aoi, scale: int = 30) -> float:
    """
    Calculates the area (km²) of a boolean/0-1 mask image within an AOI.

    Parameters
    ----------
    mask_image : ee.Image
        A boolean mask (e.g. `forest_2013.And(forest_2024.Not())`).
    aoi : ee.Geometry
        Region to reduce over.
    scale : int
        Nominal pixel scale in meters used for the reduction (30 m for
        Landsat-resolution parity even when Sentinel-2 is involved, to
        keep before/after comparisons scale-consistent).

    Returns
    -------
    float
        Area in km², rounded to 2 decimal places. Returns 0.0 on failure.
    """
    import ee

    try:
        area_image = mask_image.selfMask().multiply(ee.Image.pixelArea())
        stats = area_image.reduceRegion(
            reducer=ee.Reducer.sum(),
            geometry=aoi,
            scale=scale,
            maxPixels=1e13,
        )
        # The band name after normalizedDifference-derived masks stays the
        # same as the source index band; selfMask/multiply keeps it, so grab
        # the first (only) value regardless of its key.
        values = stats.getInfo()
        area_m2 = next(iter(values.values())) if values else 0
        area_m2 = area_m2 or 0
        return round(area_m2 / 1e6, 2)
    except Exception as exc:  # noqa: BLE001
        print(f"[gee_utils] calculate_area_km2 failed: {exc}")
        return 0.0


# ----------------------------------------------------------------------------
# Multi-year trend extraction
# ----------------------------------------------------------------------------
# Seasonal windows chosen to minimize cloud cover / transient snow noise,
# matching the same rationale used in the standalone analysis scripts.
_SEASONAL_WINDOWS = {
    "NDVI": ("06-01", "10-01"),   # Dry season (Rondônia)
    "NDBI": ("10-01", "03-01"),   # Post-monsoon dry season (Lahore) -- spans year boundary
    "NDSI": ("08-01", "09-30"),   # Late summer melt minimum (Baltoro)
}


def get_yearly_index_trend(aoi, index_name: str, start_year: int, end_year: int):
    """
    Computes the AOI-mean value of `index_name` for each year in
    [start_year, end_year] using a consistent Landsat 8 baseline (L8 has
    continuous coverage across the full 2013-2024 window, avoiding
    sensor-switch artifacts in the trend line).

    Returns
    -------
    list[dict]
        e.g. [{"year": 2015, "value": 0.53}, {"year": 2016, "value": 0.55}, ...]
        Years for which no cloud-free composite could be built are omitted.
    """
    import ee

    start_md, end_md = _SEASONAL_WINDOWS.get(index_name, ("06-01", "10-01"))
    trend = []

    for year in range(start_year, end_year + 1):
        try:
            start_date = f"{year}-{start_md}"
            # NDBI window spans into the following calendar year (Oct->Mar)
            if index_name == "NDBI":
                end_date = f"{year + 1}-{end_md}"
            else:
                end_date = f"{year}-{end_md}"

            composite = get_landsat8_composite(aoi, start_date, end_date)
            index_img = compute_index(composite, index_name, "L8")

            stats = index_img.reduceRegion(
                reducer=ee.Reducer.mean(),
                geometry=aoi,
                scale=100,
                maxPixels=1e13,
            ).getInfo()

            value = stats.get(index_name)
            if value is not None:
                trend.append({"year": year, "value": round(float(value), 4)})
        except Exception as exc:  # noqa: BLE001
            print(f"[gee_utils] Trend computation failed for year {year}: {exc}")
            continue

    return trend
