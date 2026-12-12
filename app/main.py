"""
main.py
=======
Landing page for the Global Environmental Change Detection Dashboard.

Presents three case-study module cards (Deforestation, Urban Sprawl,
Glacier Retreat) with quick-glance stats pulled from each module's cached
JSON (if already generated), plus navigation buttons into the multipage
Streamlit app.
"""

import os
import json
import streamlit as st

st.set_page_config(
    page_title="Global Environmental Change Detection Dashboard",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Shared custom CSS
# ---------------------------------------------------------------------------
CSS_PATH = os.path.join(os.path.dirname(__file__), "style", "custom.css")
if os.path.exists(CSS_PATH):
    with open(CSS_PATH, encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")


def _load_json(filename):
    path = os.path.join(DATA_DIR, filename)
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None
    return None


deforest_data = _load_json("deforestation_results.json")
urban_data = _load_json("urban_sprawl_results.json")
glacier_data = _load_json("glacier_retreat_results.json")

# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🌍 About This Platform")
    st.write(
        "An Earth Observation analytics suite built on **Google Earth "
        "Engine** to quantify land-cover change between 2013 and 2024 "
        "across three biomes."
    )
    st.markdown("---")
    st.markdown("### ⚙️ GEE Cloud Project")
    st.code("titanium-campus-504419-g8", language=None)
    st.markdown("---")
    st.markdown("### 🧭 Navigate")
    st.page_link("main.py", label="Overview", icon="🏠")
    st.page_link("pages/1_Deforestation.py", label="Deforestation", icon="🌳")
    st.page_link("pages/2_Urban_Sprawl.py", label="Urban Sprawl", icon="🏙️")
    st.page_link("pages/3_Glacier_Retreat.py", label="Glacier Retreat", icon="🧊")
    st.markdown("---")
    st.caption("Landsat 8 · Sentinel-2 · Google Earth Engine")

# ---------------------------------------------------------------------------
# Hero header
# ---------------------------------------------------------------------------
st.markdown('<div class="hero-badge">🛰️ Earth Observation · 2013 – 2024</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-title">Global Environmental Change<br>Detection Dashboard</div>', unsafe_allow_html=True)
st.markdown(
    """
    <p class="hero-subtitle">
    A geospatial analytics platform powered by <b>Streamlit</b> and
    <b>Google Earth Engine</b>, combining Landsat&nbsp;8 and Sentinel-2
    surface reflectance imagery to detect and quantify land-cover change
    across three environmentally significant regions.
    </p>
    """,
    unsafe_allow_html=True,
)

# Quick summary stat row (only populated once cached JSON exists)
def _metric_or_dash(data, key="metric_value_km2"):
    return f"{data[key]} km²" if data else "—"

st.markdown(
    f"""
    <div class="hero-stats-row">
        <div class="hero-stat"><div class="num">{_metric_or_dash(deforest_data)}</div><div class="lbl">Forest Loss · Rondônia</div></div>
        <div class="hero-stat"><div class="num">{_metric_or_dash(urban_data)}</div><div class="lbl">Built-up Growth · Lahore</div></div>
        <div class="hero-stat"><div class="num">{_metric_or_dash(glacier_data)}</div><div class="lbl">Ice Extent Change · Baltoro</div></div>
        <div class="hero-stat"><div class="num">11</div><div class="lbl">Years Monitored</div></div>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="section-header">📊 CASE STUDIES &amp; ANALYSIS MODULES</div>', unsafe_allow_html=True)

col1, col2, col3 = st.columns(3, gap="medium")

with col1:
    st.markdown(
        """
        <div class="css-card" style="--accent:#2E7D32;">
            <h3>🌳 Deforestation</h3>
            <p class="loc-tag">📍 Rondônia, Brazil</p>
            <p class="desc">NDVI-based detection of tropical rainforest
            canopy loss along agricultural expansion fronts near the
            BR-364 highway corridor.</p>
            <span class="chip" style="color:#81C784; border-color:rgba(46,125,50,0.35); background:rgba(46,125,50,0.12);">
                🎯 Canopy Loss · NDVI ≥ 0.65
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Open Deforestation Module →", key="btn_def", use_container_width=True):
        st.switch_page("pages/1_Deforestation.py")

with col2:
    st.markdown(
        """
        <div class="css-card" style="--accent:#4FC3F7;">
            <h3>🏙️ Urban Sprawl</h3>
            <p class="loc-tag">📍 Lahore, Pakistan</p>
            <p class="desc">NDBI-driven quantification of rapid urban
            expansion and agricultural land conversion in and around
            metropolitan Lahore.</p>
            <span class="chip" style="color:#81D4FA; border-color:rgba(79,195,247,0.35); background:rgba(79,195,247,0.12);">
                🎯 Built-up Growth · NDBI ≥ 0.0
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Open Urban Sprawl Module →", key="btn_urb", use_container_width=True):
        st.switch_page("pages/2_Urban_Sprawl.py")

with col3:
    st.markdown(
        """
        <div class="css-card" style="--accent:#80DEEA;">
            <h3>🧊 Glacier Retreat</h3>
            <p class="loc-tag">📍 Baltoro Glacier, Karakoram</p>
            <p class="desc">NDSI tracking of high-altitude ice/snow extent,
            contextualized against the counter-intuitive
            <b>Karakoram Anomaly</b>.</p>
            <span class="chip" style="color:#80DEEA; border-color:rgba(128,222,234,0.35); background:rgba(128,222,234,0.12);">
                🎯 Ice/Snow Extent · NDSI ≥ 0.40
            </span>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("Open Glacier Module →", key="btn_glac", use_container_width=True):
        st.switch_page("pages/3_Glacier_Retreat.py")

st.markdown('<div class="section-header">🛰️ METHODOLOGY OVERVIEW</div>', unsafe_allow_html=True)

m1, m2, m3, m4 = st.columns(4)
with m1:
    st.markdown("**1. Composite Building**")
    st.caption("Cloud-masked median composites from Landsat 8 (2013) and Sentinel-2 (2024) surface-reflectance collections, filtered to low-cloud seasonal windows.")
with m2:
    st.markdown("**2. Spectral Indices**")
    st.caption("Sensor-aware NDVI / NDBI / NDSI computed from harmonized band mappings between Landsat 8 and Sentinel-2.")
with m3:
    st.markdown("**3. Change Masking**")
    st.caption("Boolean thresholding + logical AND/NOT operations isolate pixels that transitioned class between the baseline and comparison years.")
with m4:
    st.markdown("**4. Area & Trend**")
    st.caption("`ee.Image.pixelArea()` reduction yields km² change stats; yearly Landsat 8 composites (2015-2024) build the long-term trend line.")

st.markdown(
    """
    <div class="custom-footer">
        Developed by <b>Eishal Nadeem</b> | Remote Sensing &amp; Geospatial Analytics<br>
        Powered by Google Earth Engine · Cloud Project <code>titanium-campus-504419-g8</code><br>
        <a href="https://github.com" target="_blank">GitHub</a> • <a href="https://linkedin.com" target="_blank">LinkedIn</a>
    </div>
    """,
    unsafe_allow_html=True,
)
