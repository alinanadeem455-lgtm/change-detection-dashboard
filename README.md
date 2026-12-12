# 🌍 Global Environmental Change Detection Dashboard

A geospatial analytics web application powered by **Streamlit**, **Google Earth Engine (GEE)**, and **geemap**. This project monitors environmental dynamics across three distinct terrestrial biomes between **2013 and 2024** using Landsat 8 and Sentinel-2 satellite imagery.

Google Earth Engine Cloud Project: **`titanium-campus-504419-g8`**

---

## ✅ Currently Completed Features

- **Landing page** (`app/main.py`) with 3 interactive module cards, live-ish quick-stats row, methodology overview, and dark "glassy" UI.
- **3 fully wired analysis modules**, each with:
  - Headline change metric (km²) + secondary stat mini-cards
  - Dark-mode Folium map (`CartoDB dark_matter` tiles) with the AOI boundary drawn as a polygon
  - **Live optional overlay**: if a real Earth Engine session initializes in the running process, the current year's spectral-index raster is streamed onto the map via `geemap.ee_tile_layer()`. If no EE session is available, the map still renders correctly with just the AOI boundary (no crash, no blank map).
  - 10-year (2015–2024) mean-index trend line chart in Plotly, dark theme (`#1A1E27` paper/plot background)
  - Sidebar methodology panel (sensors, index, threshold, seasonal window)
  - **Graceful missing-data handling**: if the cached JSON hasn't been generated yet, the page shows a clean `st.warning()` + `st.info()` telling the user exactly which script to run — never a raw `FileNotFoundError` traceback.
- **Shared GEE utility layer** (`src/gee_utils.py`): auth/session init against Cloud Project `titanium-campus-504419-g8`, QA/cloud bit-masking for Landsat 8 C2 SR (`QA_PIXEL`) and Sentinel-2 SR (`QA60`), cloud-masked median compositing, sensor-aware NDVI/NDBI/NDSI computation, `pixelArea()`-based km² change calculation, and multi-year trend extraction.
- **3 standalone analysis scripts** (`src/deforestation.py`, `src/urban_sprawl.py`, `src/glacier_retreat.py`) that each independently authenticate to GEE, run the full before/after change analysis, and write a cached JSON payload to `data/`.
- **Karakoram Anomaly methodology note** on the Glacier Retreat page — a dedicated, always-visible section (plus sidebar callout) explaining why local Baltoro Glacier ice-extent figures should not be generalized to global glacier-retreat trends.
- Dark theme end-to-end: `.streamlit/config.toml` (native Streamlit theme engine) + `app/style/custom.css` (Inter font, `#12151C` background, card/metric/section styling, hover states, custom scrollbar, status pills for live-vs-cached data).
- Fully working Python environment with **zero compilation errors** (pandas/numpy install from prebuilt wheels — see "Environment Notes" below).

## 🗺️ Module Summary

| Module | Location | Index | Baseline → Comparison |
|---|---|---|---|
| 🌳 Deforestation | Rondônia, Brazil | NDVI (canopy) | Landsat 8 (2013) → Sentinel-2 (2024) |
| 🏙️ Urban Sprawl | Lahore, Pakistan | NDBI (built-up) | Landsat 8 (2013/14) → Sentinel-2 (2023/24) |
| 🧊 Glacier Retreat | Baltoro Glacier, Karakoram | NDSI (ice/snow) | Landsat 8 (2013) → Sentinel-2 (2024) |

## 📍 Functional Entry Points (Pages / Routes)

Streamlit's multipage router strips the leading `N_` ordering prefix from the URL slug (it's only used for sidebar/file ordering), so the live routes are:

| Page file | Route | Purpose |
|---|---|---|
| `app/main.py` | `/` | Landing page — 3 module cards, hero stats, methodology overview |
| `app/pages/1_Deforestation.py` | `/Deforestation` | Deforestation module (Rondônia) |
| `app/pages/2_Urban_Sprawl.py` | `/Urban_Sprawl` | Urban Sprawl module (Lahore) |
| `app/pages/3_Glacier_Retreat.py` | `/Glacier_Retreat` | Glacier Retreat module (Baltoro) — includes Karakoram Anomaly note |

No query parameters are required by any page; all data is sourced from the cached JSON files in `data/`.

## 📁 Project Directory Structure

```
change-detection-dashboard/
├── .streamlit/
│   └── config.toml                # Dark theme configuration
├── app/
│   ├── main.py                    # Landing page with 3 module cards
│   ├── style/
│   │   └── custom.css             # Inter font, dark background #12151C, card styling
│   └── pages/
│       ├── 1_Deforestation.py
│       ├── 2_Urban_Sprawl.py
│       └── 3_Glacier_Retreat.py
├── src/
│   ├── gee_utils.py               # Shared auth, QA bitmasking, compositing, index calc, area calc
│   ├── deforestation.py           # Standalone script -> saves data/deforestation_results.json
│   ├── urban_sprawl.py            # Standalone script -> saves data/urban_sprawl_results.json
│   └── glacier_retreat.py         # Standalone script -> saves data/glacier_retreat_results.json
├── data/
│   └── .gitkeep                   # Cached JSON outputs location (JSON files are git-ignored)
├── requirements.txt               # Pinned dependencies, compatible with Python 3.9–3.13
├── .gitignore                     # Excludes .venv/, .streamlit/secrets.toml, data/*.json
└── README.md
```

## 🗄️ Data Models & Storage

No database is used — this is a static-computation + cached-file architecture:

- **Storage**: Local JSON files in `data/` (one per module), each written by the corresponding `src/*.py` script and read by the corresponding `app/pages/*.py` page.
- **JSON schema** (identical shape across all 3 modules):
  ```json
  {
    "location": "string",
    "coordinates": [[lon, lat], ...],
    "center": [lat, lon],
    "metric_label": "string",
    "metric_value_km2": 0.0,
    "secondary_metric_km2": 0.0,
    "trend": [{"year": 2015, "value": 0.0}, ...],
    "methodology": {
      "sensor_baseline": "string",
      "sensor_comparison": "string",
      "index": "string",
      "...threshold key...": "string",
      "date_range": "string",
      "scientific_note": "string (glacier module only)"
    }
  }
  ```
- **Live layer (optional)**: when a real GEE session is active in-process, `gee_utils.get_landsat8_composite()` + `compute_index()` compute a fresh raster tile layer on the fly via `geemap.ee_tile_layer()` — this is never persisted, only rendered.

## 🧑‍💻 User Guide

1. Open the landing page — see the three module cards with quick-glance stats (populated once you've run the analysis scripts at least once).
2. Click **"Open Deforestation Module"** / **"Open Urban Sprawl Module"** / **"Open Glacier Module"**, or use the sidebar navigation.
3. Each module page shows:
   - A status pill: **green "Live"** if your GEE session is active in this Streamlit process, **yellow "Cached"** otherwise.
   - The headline change metric card, map, and 10-year trend chart.
   - A methodology panel in the sidebar (and, for Glacier Retreat, a dedicated Karakoram Anomaly note on the page itself).
4. If a page shows a warning instead of data, run the indicated `python src/<module>.py` command from the project root, then refresh the page.

---

## 🛠️ Tech Stack

- **Frontend/UI:** Streamlit, `streamlit-folium`, Custom CSS (Inter font, dark palette)
- **Geospatial Processing:** Google Earth Engine Python API (`earthengine-api`), `geemap`, Folium
- **Data Visualization:** Plotly, Pandas, NumPy

---

## ⚠️ Environment Notes — Why Your Original Setup Failed

Your uploaded project's bundled `.venv` was built against **Python 3.15**. That's the direct cause of both symptoms you hit:

1. **"pandas compilation error"** — `pandas` (and several of its dependencies) do not yet ship prebuilt binary wheels for brand-new CPython releases like 3.15 on most platforms. Without a wheel, `pip` falls back to compiling pandas from C source, which requires a full build toolchain and frequently fails or times out in a typical dev machine / VS Code setup.
2. Downstream on that same fragile toolchain, other native-extension packages (numpy, pyarrow, etc., pulled in transitively by `geemap`/`streamlit`) hit the same wheel-availability problem.

**Fix applied in this rebuild:**
- `requirements.txt` now pins `pandas==2.2.3` (first pandas release with Python 3.13 wheels) and conditionally pins `numpy` (`1.26.4` for <3.13, `2.1.3` for ≥3.13) via PEP 508 environment markers.
- Recommended interpreter range is **Python 3.9 – 3.13**. Avoid installing into a brand-new Python version (3.14/3.15) the same week it's released — wait for the ecosystem's wheels to catch up, or just use 3.11/3.12 which have full wheel coverage today.
- Two extra compatibility pins were needed for `geemap` on very new stacks:
  - `setuptools>=70.0.0,<81` — `geemap`'s `conversion.py` still imports the legacy `pkg_resources` API, which `setuptools>=81` removed.
  - `ipython<8.19` — `geemap`'s `map_widgets.py` imports `IPython.core.display.display`, which was removed from that module path in newer IPython.
- This exact pinned set was verified in this rebuild to install **with zero source compilation** and all imports (`streamlit`, `folium`, `plotly`, `pandas`, `numpy`, `ee`, `geemap`, `streamlit_folium`) succeed cleanly.

---

## 🚀 Setup & Run Instructions (VS Code / Terminal)

### Prerequisites
- Python 3.9 – 3.13 installed (see note above — avoid the very latest point release the week it ships)
- A Google Cloud account with Earth Engine enabled on Cloud Project **`titanium-campus-504419-g8`**

### Step 1 — Get the code into VS Code
```bash
cd change-detection-dashboard
code .
```

### Step 2 — Create and activate a virtual environment
```bash
# Windows (PowerShell)
python -m venv .venv
.venv\Scripts\Activate.ps1

# macOS / Linux
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3 — Install dependencies (no compilation, ~1–2 minutes)
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4 — Authenticate with Google Earth Engine (one-time)
```bash
earthengine authenticate
```
This opens a browser window to sign in with the Google account that has access to Cloud Project `titanium-campus-504419-g8`. Credentials are cached locally afterward — you won't need to repeat this on every run.

> Headless/server alternative: create a GEE-enabled service account, download its JSON key, and set:
> ```bash
> export GEE_SERVICE_ACCOUNT_FILE=/path/to/service-account-key.json   # macOS/Linux
> setx GEE_SERVICE_ACCOUNT_FILE "C:\path\to\service-account-key.json" # Windows
> ```

### Step 5 — Generate the cached analysis results
Run each standalone script once (each takes ~30–90s depending on GEE server load):
```bash
python src/deforestation.py
python src/urban_sprawl.py
python src/glacier_retreat.py
```
Each prints progress (`[1/4] ... [4/4] ...`) and writes its JSON to `data/`.

### Step 6 — Launch the Streamlit dashboard
```bash
streamlit run app/main.py
```
Open the URL Streamlit prints (typically `http://localhost:8501`).

### Optional — Re-run analysis with fresh imagery later
Just re-run the relevant script from Step 5 again; it overwrites its JSON file. The dashboard picks up new data on next page refresh — no restart needed.

---

## 🧪 What Was Fixed From Your Original Upload

1. **Missing `src/gee_utils.py`** — your three analysis scripts (`deforestation.py`, `urban_sprawl.py`, `glacier_retreat.py`) all imported from it, but the file was never included in the upload, so nothing could run. Rebuilt from scratch with auth, cloud-masking, compositing, sensor-aware index math, area calc, and multi-year trend extraction.
2. **Python 3.15 `.venv` bundled in the zip** — root cause of the pandas compile error (see "Environment Notes" above). Removed; `requirements.txt` now targets 3.9–3.13 with wheel-safe pins.
3. **Page filenames** — were `Deforestation.py` / `Urban_Sprawl.py` / `Glacier_Retreat.py` (no numeric prefix). Renamed to `1_Deforestation.py` / `2_Urban_Sprawl.py` / `3_Glacier_Retreat.py` to match the required spec and to control sidebar ordering.
4. **Relative import robustness** — every `src/*.py` script now explicitly does `sys.path.append(os.path.abspath(os.path.dirname(__file__)))` before `from gee_utils import ...`, so `python src/deforestation.py` works from any working directory, not just the project root.
5. **`forest_2013.and_(...)` / `.and_()` calls** — the original scripts called the private-looking `and_()` alias; standardized to the public `ee.Image.And()` API used throughout `gee_utils.py` and all three scripts for consistency.
6. **CRLF line endings** throughout the original files — normalized to LF.
7. **Graceful missing-JSON handling** — confirmed/hardened in every page: `st.warning()` + `st.info()` + `st.stop()`, never a raw traceback.
8. **UI/UX polish** — richer landing-page hero section with live quick-stats, card hover animations, live-vs-cached status pills on each module page, mini-stat pill rows next to headline metrics, spline-smoothed area-filled Plotly trend lines, and a dedicated always-visible Karakoram Anomaly section on the Glacier Retreat page (not just buried in the sidebar).

---

## 🧭 Not Yet Implemented / Suggested Next Steps

- **Scheduled re-computation**: currently the 3 scripts must be run manually. A next step would be a small cron/Cloud Scheduler + Cloud Function (or GitHub Actions cron job) that re-runs them periodically and commits fresh JSON.
- **Historical imagery slider**: currently only the two endpoint years (2013 vs 2024) get change-masked; a year-by-year animated slider over the Folium map would be a natural extension using `geemap`'s built-in time-slider widgets.
- **Authentication for multi-user deployment**: if deployed for multiple users (e.g. via Streamlit Community Cloud), add a shared GEE service-account secret via `.streamlit/secrets.toml` (already git-ignored) instead of relying on personal `earthengine authenticate` sessions.
- **Automated tests**: add `pytest` coverage for `gee_utils.py`'s pure-Python helpers (e.g. `_SEASONAL_WINDOWS` logic) and a smoke test that mocks `ee.Initialize` to validate the standalone scripts' JSON output shape.
- **Additional biomes/modules**: the module-card + page pattern is designed to be copy-pasted for a 4th/5th case study with minimal changes (new AOI, new `src/*.py`, new `app/pages/*.py`).

---

## 📦 Deployment Note

This is a **Streamlit + Google Earth Engine** application — it requires a persistent Python server process (for EE session state, Folium/geemap rendering, and Plotly). It is **not** a Cloudflare Pages/Workers-compatible app (no Node.js runtime, no edge-function model, GEE Python SDK has no JS equivalent with parity). Deploy it to a Python-hosting platform instead, e.g.:
- **Streamlit Community Cloud** (free tier, GitHub-connected, easiest for this stack)
- **Any VM/container host** (Render, Railway, Fly.io, a small VPS) running `streamlit run app/main.py --server.port $PORT --server.address 0.0.0.0`

---

Developed by **Eishal Nadeem** | Remote Sensing & Geospatial Analytics
Powered by Google Earth Engine · Cloud Project `titanium-campus-504419-g8`
