"""
2_Urban_Sprawl.py
==================
Urban Sprawl module page: Lahore, Pakistan — NDBI-based built-up growth
(2013 vs 2024).

Reads the cached JSON produced by `src/urban_sprawl.py`. If missing,
shows a clean warning (never a raw FileNotFoundError) instructing the
user to run the standalone script first. Displays a dark-mode Folium map
with the AOI boundary, optionally overlaying a live NDBI tile layer via
geemap if an Earth Engine session is available, plus a 10-year NDBI
trend line chart (Plotly, dark theme).
"""

import os
import sys
import json

import streamlit as st
import folium
import plotly.graph_objects as go
from streamlit_folium import st_folium

# Allow `from gee_utils import ...` regardless of cwd.
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src")))
from gee_utils import init_gee, get_landsat8_composite, compute_index  # noqa: E402

st.set_page_config(page_title="Urban Sprawl | Lahore, Pakistan", page_icon="🏙️", layout="wide")

CSS_PATH = os.path.join(os.path.dirname(__file__), "..", "style", "custom.css")
if os.path.exists(CSS_PATH):
    with open(CSS_PATH, encoding="utf-8") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)

DATA_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data", "urban_sprawl_results.json")

with st.sidebar:
    st.page_link("main.py", label="Overview", icon="🏠")
    st.page_link("pages/1_Deforestation.py", label="Deforestation", icon="🌳")
    st.page_link("pages/2_Urban_Sprawl.py", label="Urban Sprawl", icon="🏙️")
    st.page_link("pages/3_Glacier_Retreat.py", label="Glacier Retreat", icon="🧊")
    st.markdown("---")

st.title("🏙️ Urban Sprawl Analysis: Lahore, Pakistan")
st.caption("NDBI-based built-up growth detection · Landsat 8 (2013) vs Sentinel-2 (2024)")

if not os.path.exists(DATA_PATH):
    st.warning(
        "⚠️ Cached analysis file missing (`data/urban_sprawl_results.json`). "
        "Please run the following command from the project root to generate "
        "results before viewing this page:\n\n"
        "```bash\npython src/urban_sprawl.py\n```"
    )
    st.info(
        "This requires a working Google Earth Engine session authenticated "
        "against Cloud Project **titanium-campus-504419-g8**. See the README for "
        "one-time `earthengine authenticate` setup."
    )
    st.stop()

with open(DATA_PATH, encoding="utf-8") as f:
    data = json.load(f)

ee_live = init_gee()
if ee_live:
    st.markdown('<div class="status-pill live"><span class="status-dot"></span>Live Earth Engine session active — overlaying real-time NDBI tiles</div>', unsafe_allow_html=True)
else:
    st.markdown('<div class="status-pill cached"><span class="status-dot"></span>Showing cached results — AOI boundary only (no live EE session)</div>', unsafe_allow_html=True)

st.markdown(
    f"""
    <div class="metric-card-urban">
        <div class="metric-lbl">{data['metric_label']}</div>
        <div class="metric-val" style="color:#4FC3F7;">{data['metric_value_km2']} <span style="font-size:1.4rem;">km²</span></div>
        <p style="color:#9CA3AF; margin-top:8px; font-size:0.9rem;">
            Newly converted built-up area detected between the 2013/14
            and 2023/24 winter composites.
        </p>
        <div class="mini-stat-row">
            <div class="mini-stat"><div class="v" style="color:#81D4FA;">{data.get('secondary_metric_km2', '—')} km²</div><div class="l">Total Built-up (2024)</div></div>
            <div class="mini-stat"><div class="v">{data['methodology']['built_threshold']}</div><div class="l">Built-up Threshold</div></div>
            <div class="mini-stat"><div class="v">{data['methodology']['date_range']}</div><div class="l">Seasonal Window</div></div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

col_map, col_chart = st.columns([1.2, 1], gap="medium")

with col_map:
    st.markdown('<div class="section-header">🗺️ SPATIAL DISTRIBUTION MAP</div>', unsafe_allow_html=True)
    center = data["center"]
    m = folium.Map(location=center, zoom_start=11, tiles="OpenStreetMap")

    coords = data["coordinates"]
    folium.Polygon(
        locations=[[pt[1], pt[0]] for pt in coords],
        color="#4FC3F7",
        weight=2,
        fill=True,
        fill_color="#4FC3F7",
        fill_opacity=0.08,
        tooltip="Lahore AOI",
    ).add_to(m)

    if ee_live:
        try:
            import geemap
            import ee

            aoi = ee.Geometry.Polygon([coords])
            img_2024 = get_landsat8_composite(aoi, "2023-10-01", "2024-03-01")
            ndbi_2024 = compute_index(img_2024, "NDBI", "L8")
            tile_layer = geemap.ee_tile_layer(
                ndbi_2024,
                {"min": -0.3, "max": 0.3, "palette": ["blue", "white", "red"]},
                "NDBI 2024 (Live)",
            )
            tile_layer.add_to(m)
            folium.LayerControl(collapsed=False).add_to(m)
        except Exception as exc:  # noqa: BLE001
            st.caption(f"Live tile overlay unavailable: {exc}")

    st_folium(m, width="100%", height=460, returned_objects=[])

with col_chart:
    st.markdown('<div class="section-header">📈 10-YEAR MEAN NDBI TREND (2015-2024)</div>', unsafe_allow_html=True)
    trend = data.get("trend", [])
    if trend:
        years = [t["year"] for t in trend]
        values = [t["value"] for t in trend]

        fig = go.Figure()
        fig.add_trace(
            go.Scatter(
                x=years,
                y=values,
                mode="lines+markers",
                line=dict(color="#4FC3F7", width=3, shape="spline"),
                marker=dict(size=8, color="#81D4FA", line=dict(width=1, color="#12151C")),
                fill="tozeroy",
                fillcolor="rgba(79,195,247,0.12)",
                hovertemplate="Year %{x}<br>Mean NDBI: %{y:.3f}<extra></extra>",
            )
        )
        fig.update_layout(
            paper_bgcolor="#1A1E27",
            plot_bgcolor="#1A1E27",
            font=dict(color="#F5F5F5", family="Inter"),
            xaxis=dict(gridcolor="#232838", showgrid=True, title="Year", dtick=1),
            yaxis=dict(gridcolor="#232838", showgrid=True, title="Mean NDBI"),
            margin=dict(l=20, r=20, t=20, b=20),
            height=460,
            hovermode="x unified",
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No trend data available in the cached results.")

with st.sidebar:
    st.markdown("### 🔬 Methodology &amp; Specs")
    m_info = data["methodology"]
    st.write(f"**Baseline Sensor:** {m_info['sensor_baseline']}")
    st.write(f"**Comparison Sensor:** {m_info['sensor_comparison']}")
    st.write(f"**Index:** {m_info['index']}")
    st.write(f"**Threshold:** {m_info['built_threshold']}")
    st.write(f"**Seasonal Window:** {m_info['date_range']}")

st.markdown(
    """
    <div class="custom-footer">
        Developed by <b>Eishal Nadeem</b> | Remote Sensing &amp; Geospatial Analytics
    </div>
    """,
    unsafe_allow_html=True,
)
