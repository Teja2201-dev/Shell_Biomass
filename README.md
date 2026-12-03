# AI-Based Estimation of Post-Harvest Groundnut Shell Biomass & Utilization Potential

An end-to-end machine learning web platform that estimates post-harvest groundnut shell biomass yield (`kg/ha`) and recoverable bioenergy potential across 11 major groundnut-producing districts of Andhra Pradesh, India, by combining multi-source **Earth observation satellite vegetation indices (MODIS Terra 250m)**, **agro-climatology (NASA POWER)**, **root-zone soil wetness**, and **historical agricultural records (ICRISAT)** with **Explainable AI (TreeSHAP)** and a **Circular Economy Industrial Off-Taker Marketplace**.

- **Live Application:** [https://shell-biomass.onrender.com](https://shell-biomass.onrender.com)
- **GitHub Repository:** [https://github.com/Teja2201-dev/Shell_Biomass](https://github.com/Teja2201-dev/Shell_Biomass)

---

## Table of Contents

1. [Problem Statement & Motivation](#1-problem-statement--motivation)
2. [Project Objectives](#2-project-objectives)
3. [Key Application Features](#3-key-application-features)
4. [Technology Stack](#4-technology-stack)
5. [System Architecture & Prediction Workflow](#5-system-architecture--prediction-workflow)
6. [ML Model Overview & Evaluation](#6-ml-model-overview--evaluation)
7. [Dataset Sources & Preprocessing](#7-dataset-sources--preprocessing)
8. [Repository Structure](#8-repository-structure)
9. [Installation Prerequisites](#9-installation-prerequisites)
10. [Local Setup & Execution](#10-local-setup--execution)
11. [Application Usage Guide](#11-application-usage-guide)
12. [Testing Instructions](#12-testing-instructions)
13. [Deployment Information](#13-deployment-information)
14. [Research Documents, Figures & Outputs](#14-research-documents-figures--outputs)
15. [Limitations & Future Enhancements](#15-limitations--future-enhancements)
16. [License & Acknowledgements](#16-license--acknowledgements)

---

## 1. Problem Statement & Motivation

Andhra Pradesh is one of India's primary groundnut-producing corridors. After harvesting and decortication, large volumes of fibrous groundnut shell residue accumulate across semi-arid and coastal farming districts (such as Ananthapur, Chittoor, Kurnool, and Kadapa YSR). When left unused or burned in open fields, this residue creates particulate pollution and wastes a high-calorific biomass resource suitable for industrial thermal co-firing, briquetting, electricity generation, and biochar production.

Accurately estimating regional post-harvest shell availability is challenging because crop yield depends heavily on coupled seasonal rainfall, heat stress, soil moisture, and canopy vigor. Reliable district-scale and parcel-level estimation paired with transparent model explanations and concrete industrial buyer logistics bridges the gap between agricultural waste generation and clean industrial energy utilization.

---

## 2. Project Objectives

1. **Multi-Source Data Fusion:** Integrate historical ICRISAT district-level crop statistics with NASA POWER daily meteorology/soil moisture and MODIS Terra (`MOD13Q1`) satellite vegetation indices across 11 districts over 18 cropping seasons (2000–2017; 198 district-year records).
2. **Variance-Reduced Biomass Prediction:** Train and benchmark linear, bagging, and gradient-boosted regressors, combining top tree models into a soft-weighted `VotingRegressor` ensemble to predict shell biomass yield (`kg/ha`).
3. **Transparent Explainability (XAI):** Compute global and local district-season TreeSHAP feature attributions alongside plain-English agronomic narratives.
4. **Downstream Utilization & Marketplace Economics:** Translate predicted biomass mass into clean electricity (`MWh`), briquette (`85%` mass conversion), biochar (`35%` pyrolysis yield), coal displacement, `CO2` avoidance, and route-specific net profit/savings across 23 industrial plants stored in SQLite.

---

## 3. Key Application Features

The modular Flask web application ([APP.py](APP.py) + [02_BACKEND/backend/](02_BACKEND/backend/)) provides seven interactive views and supporting JSON/media endpoints:

- **Regional Dashboard & Estimator (`GET /`)**
  - Interactive district (11 districts) and season (`2000`–`2017`) selector computing regional biomass (`kg/ha`, `Tonnes`), electricity (`MWh`), and `CO2` offset with plain-English summaries and tabbed reference views (Regional Biomass Board, 9-Stage ML Pipeline explorer, Shell Utilization economics, Platform Tools).
- **Custom Farm Land Predictor (`GET, POST /predict`)**
  - Estimates shell biomass for custom land parcels in **Acres** or **Hectares** under selectable soil moisture profiles (`normal`, `dry`, `irrigated`), weather regimes (`normal`, `drought`, `abundant`), and ML architectures (`hybrid`, `rf`, `xgb`), returning local TreeSHAP drivers and nearby buyers.
- **Circular Economy Off-Taker Marketplace (`GET, POST /marketplace`, `GET /api/match_industries`, `GET /api/calculate_deal`, `POST /api/confirm_deal`)**
  - Ranks and filters **23 industrial off-takers** (cement kilns, thermal power plants, textile/sugar/paper mills) by district corridor distance, radius, and target product (`briquettes`, `pellets`, `raw_biomass`, `biochar`), computing freight cost, farmer net profit (`INR`), factory coal savings, and persisting confirmed deals to SQLite.
- **Historical & Arbitrary-Year Explorer (`GET, POST /historical`)**
  - Evaluates verified archive observations (`2000`–`2017`) against model predictions or runs climatological simulations for custom years, paired with a client-side searchable/filterable 198-row archive table.
- **Explainable AI Explorer (`GET, POST /xai`)**
  - Decomposes any district-season prediction into base expectation (`~324 kg/ha` training expectation), per-feature TreeSHAP shifts, narrative guidance, and global feature importance rankings ([figures/xai_global_feature_importance.png](figures/xai_global_feature_importance.png)).
- **Model Performance Comparison (`GET /comparison`)**
  - Displays holdout (`N=40`) MAE, RMSE, R², and MAPE across Ridge Regression, XGBoost, Random Forest, and the Improved Hybrid Voting Ensemble alongside [figures/model_comparison_metrics.png](figures/model_comparison_metrics.png).
- **Relational Database Explorer (`GET, POST /database`)**
  - Queries all 7 SQLite tables (`districts`, `biomass_observations`, `model_benchmarks`, `industrial_off_takers`, `district_utilization_summaries`, `shap_feature_attributions`, `confirmed_offtake_deals`) with parameterized keyword search and configurable row limits.

---

## 4. Technology Stack

| Layer | Technologies |
|---|---|
| **Frontend** | Server-rendered Jinja2 HTML templates, modular CSS design system ([01_FRONTEND/static/css/design-system.css](01_FRONTEND/static/css/design-system.css)) + page stylesheets, vanilla ES6 JavaScript modules, Google Fonts (`Newsreader`, `Plus Jakarta Sans`, `JetBrains Mono`) |
| **Backend** | Python `3.14.7`, Flask `>=3.0.0,<4.0.0` (application factory, blueprints, parameterized request validators, custom 404/500 HTML/JSON error handlers) |
| **Database** | SQLite 3 ([data/database/groundnut_biomass.db](data/database/groundnut_biomass.db)) with 7 normalized tables, foreign-key constraints, B-Tree indexes, versioned migrations, and repository/service layers |
| **Machine Learning & Data** | `scikit-learn` (`>=1.9.0,<1.10.0`), `xgboost` (`>=3.0.0,<4.0.0`), `shap` (`>=0.50.0,<1.0.0`), `pandas`, `numpy`, `scipy`, `matplotlib`, `requests` |
| **Deployment & Testing** | Gunicorn WSGI server (`gunicorn>=23.0.0,<28.0.0`), Render Web Service behind Cloudflare TLS, Python `unittest` & Flask `test_client()` test suites |

---

## 5. System Architecture & Prediction Workflow

The repository cleanly separates runtime web serving (`02_BACKEND/`) from offline model training and batch reporting (`03_ML_PIPELINE/`):

```text
Multi-Source Inputs (ICRISAT + NASA POWER + MODIS Terra)
        │
        ▼
Offline Preprocessing & Target Derivation (scripts/01..05, 03_ML_PIPELINE/)
        │
        ▼
Trained VotingRegressor Ensemble ──► 04_MODELS/hybrid_biomass_model.pkl
        │                                       │
        ▼                                       ▼
Offline Analysis & Figures            Runtime Flask App (APP.py → backend.create_app)
  • outputs/*.csv                       ├── /            Regional Telemetry Dashboard
  • figures/*.png                       ├── /predict     Custom Land Scenario + SHAP
  • data/database/groundnut_biomass.db  ├── /marketplace Corridor Matching + SQLite Deals
                                        ├── /historical  2000–2017 Archive & Year Search
                                        ├── /xai         Global & Local TreeSHAP
                                        ├── /comparison  Model Leaderboard
                                        └── /database    7-Table SQLite Explorer
```

---

## 6. ML Model Overview & Evaluation

### Target & Feature Schema
- **Target Variable (`estimated_shell_biomass_kg_ha`):** Literature-derived shell yield computed as `Groundnut Yield (kg/ha) * 0.20` (shell mass factor applied in [scripts/05_create_target.py](scripts/05_create_target.py)).
- **Input Features (9 descriptors):**
  1. `mean_temperature_C` — Annual mean air temperature (`°C`)
  2. `mean_relative_humidity_pct` — Relative humidity (`%`)
  3. `mean_root_zone_soil_wetness` — Root-zone soil wetness fraction
  4. `annual_precipitation_mm` — Cumulative annual precipitation (`mm`)
  5. `mean_ndvi` — Annual mean MODIS NDVI greenness
  6. `mean_evi` — Annual mean MODIS EVI enhanced canopy index
  7. `ndvi_std` — Intra-annual NDVI seasonal variability
  8. `evi_std` — Intra-annual EVI seasonal variability
  9. `valid_observations` — Quality-filtered MODIS observations per year

### Improved Hybrid Ensemble Architecture
Defined in [03_ML_PIPELINE/ml_pipeline/training/train_models.py](03_ML_PIPELINE/ml_pipeline/training/train_models.py), the production model is a soft-weighted `VotingRegressor` combining three tree ensembles (`weights=[0.25, 0.15, 0.60]`):
- **Random Forest Regressor** (`n_estimators=300`, `min_samples_leaf=2`, weight `0.25`)
- **XGBoost Regressor** (`n_estimators=300`, `max_depth=4`, `learning_rate=0.05`, `subsample=0.8`, `colsample_bytree=0.8`, weight `0.15`)
- **Extra Trees Regressor** (`n_estimators=300`, `max_depth=8`, `min_samples_leaf=2`, weight `0.60`)

### Holdout Benchmark Results (`N=40`, 20% Test Split, `random_state=42`)
Recorded in [outputs/model_comparison_results.csv](outputs/model_comparison_results.csv):

| Model | MAE (`kg/ha`) | RMSE (`kg/ha`) | R² Score | MAPE (`%`) |
|---|---:|---:|---:|---:|
| Ridge Regression (Linear) | 101.2421 | 127.3219 | 0.4602 | 43.40% |
| XGBoost (Baseline) | 82.9475 | 117.1798 | 0.5428 | 32.38% |
| Random Forest (Baseline) | 76.0225 | 112.7979 | 0.5763 | 31.98% |
| **Improved Hybrid Model** | **71.4475** | **99.5706** | **0.6699** | **29.57%** |

![Model Comparison Metrics](figures/model_comparison_metrics.png)

### Feature Ablation & Global TreeSHAP Drivers
- **Ablation Study ([outputs/ablation_study_results.csv](outputs/ablation_study_results.csv)):** Weather Only (`4` features: R² `0.4338`) → Weather + NDVI/EVI (`6` features: R² `0.4994`) → Weather + Vegetation Variability (`8` features: R² `0.5495`) → All Multi-Source Features (`9` features: R² `0.5686`).
- **Top TreeSHAP Drivers ([outputs/shap_detailed_analysis.csv](outputs/shap_detailed_analysis.csv)):** Mean Temperature (`76.66 kg/ha` mean `|SHAP|`), Relative Humidity (`44.46 kg/ha`), Mean NDVI (`21.48 kg/ha`), Annual Precipitation (`12.88 kg/ha`), and Mean EVI (`12.24 kg/ha`).

![Global TreeSHAP Feature Importance](figures/xai_global_feature_importance.png)

### Utilization Conversion Parameters
In the backend conversion service ([02_BACKEND/backend/services/biomass_utilization.py](02_BACKEND/backend/services/biomass_utilization.py)):
- Net Calorific Value: `17.5 MJ/kg`
- Briquette Conversion Yield: `85%` (`0.85`)
- Slow-Pyrolysis Biochar Yield: `35%` (`0.35`)
- Thermal Power Plant Efficiency: `28%` (`0.28`, converting `GJ` to `MWh` via `1 / 3.6`)
- Coal Displacement Ratio: `0.72` tonnes thermal coal per tonne shell (`2.42` tonnes `CO2` avoided per tonne coal displaced)

---

## 7. Dataset Sources & Preprocessing

All processed datasets cover **11 Andhra Pradesh districts** across **2000–2017** (`198` complete district-year rows with zero missing values):

1. **ICRISAT District Level Database (DLD):** Groundnut cropped area (`1000 ha`), production (`1000 tonnes`), and yield (`kg/ha`) from raw files in [data/raw/](data/raw/).
2. **NASA POWER Agro-Climatology:** Daily surface meteorology and soil profile variables (`T2M`, `RH2M`, `GWETROOT`, `PRECTOTCORR`) aggregated annually per district (`scripts/02_download_nasa_all_districts.py`).
3. **MODIS Terra (`MOD13Q1` Collection 6.1, 250m):** Quality-filtered 16-day NDVI/EVI time-series subset via NASA ORNL DAAC (`scripts/03_build_modis_all_districts.py`, `scripts/build_modis_2000_2017.py`) aggregated to annual means, standard deviations, and observation counts.

For provenance details, see [data/README.md](data/README.md) and [data/raw/DATA_SOURCES.md](data/raw/DATA_SOURCES.md).

---

## 8. Repository Structure

```text
groundnut_biomass_project/
├── APP.py                       # Flask WSGI/development entry point
├── MAIN.py                      # End-to-end offline ML pipeline CLI runner
├── requirements.txt             # Python package dependencies
├── .python-version              # Target Python version (3.14.7)
├── 01_FRONTEND/                 # Jinja2 templates, page modules, CSS, JS, static assets
│   ├── templates/               # Base layout, 7 feature pages, error pages, UI partials
│   └── static/                  # Design-system CSS, page JS/CSS
├── 02_BACKEND/backend/          # Modular Flask package
│   ├── __init__.py              # Application factory (create_app)
│   ├── config.py                # Environment & path configurations
│   ├── extensions.py            # Lazy ML & SHAP runtime state loader
│   ├── database/                # SQLite schema, migrations, seeding, repositories, services
│   ├── ml/                      # Model registry, artifact loader, predictor, TreeSHAP explainer
│   ├── routes/                  # Flask blueprints (pages, prediction, marketplace, historical, xai, database, media)
│   ├── services/                # Utilization math, 23-plant industry matcher, DB facade
│   └── utils/                   # Validators, helpers, HTML/JSON error handlers
├── 03_ML_PIPELINE/ml_pipeline/  # Offline dataset prep, training, evaluation, ablation, XAI, batch analysis
├── 04_MODELS/                   # Serialized VotingRegressor artifact (hybrid_biomass_model.pkl)
├── data/
│   ├── raw/                     # Source ICRISAT CSVs, NASA POWER sample CSV, metadata docs
│   ├── processed/               # Intermediate & final merged CSVs + biomass_quick_lookup.json
│   └── database/                # Seeded SQLite database (groundnut_biomass.db)
├── scripts/                     # Stepwise data collection (01–05), modeling scripts (06–16), utilities
├── tests/                       # Backend, database, ML, route, and frontend test suites
├── outputs/                     # Benchmark, SHAP, ablation, and utilization CSV tables
├── figures/                     # Generated comparison, ablation, SHAP, and composite figures
└── docs/                        # Capstone & IEEE research reports (.docx/.pdf) and formulas doc
```

---

## 9. Installation Prerequisites

- **Python:** `3.14.7` (matching `.python-version`, or compatible Python `3.11+` / `3.14`)
- **System tools:** `pip` and `git`
- **Optional (only if re-extracting local raw MODIS `.hdf` HDF4 granules via `scripts/extract_modis_ndvi.py`):** HDF4 / `pyhdf`

---

## 10. Local Setup & Execution

### 1. Clone & Create Virtual Environment

```bash
git clone https://github.com/Teja2201-dev/Shell_Biomass.git
cd Shell_Biomass

python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Run the Web Application Locally

```bash
python APP.py
```

By default, [APP.py](APP.py) listens on `http://127.0.0.1:5001` (`HOST` defaults to `127.0.0.1`, `PORT` defaults to `5001`, avoiding macOS AirPlay conflict on port `5000`). Set `FLASK_DEBUG=true` only during local development if needed.

### 3. Run the Offline ML Pipeline (Optional)

To re-run offline model benchmarking, hybrid model training, TreeSHAP artifact generation, and district utilization summaries:

```bash
PYTHONPATH=02_BACKEND:03_ML_PIPELINE python MAIN.py
```

Pass `--no-save` to inspect pipeline metrics without overwriting saved model or CSV artifacts. Individual stage wrappers are also available in `scripts/13_improved_hybrid_model.py` through `scripts/16_xai_explanation.py`.

---

## 11. Application Usage Guide

1. **Regional Overview (`/`):** Select a district and year (`2000`–`2017`) in the Instant Regional Estimator or click **Calculate Estimate** to inspect regional shell tonnage, power generation (`MWh`), and `CO2` offsets. Use the four sticky exploration tabs to switch between the 11-district board, 9-stage pipeline details, shell product economics, and tool links.
2. **Farm Parcel Forecast (`/predict`):** Choose a district, enter cultivated area in Acres or Hectares, pick a Soil Moisture and Weather preset (or select Normal/Irrigated/Drought pills), pick a model (`hybrid`, `rf`, or `xgb`), and submit **Run Simulation** to view forecast yield, TreeSHAP feature drivers, and nearby buyer matches.
3. **Industrial Buyer Marketplace (`/marketplace`):** Adjust origin district, available shell tonnage, product preference, and maximum haulage radius (`km`). Click any off-taker card to inspect route freight deductions, producer net margin, buyer coal savings, and submit **Confirm Term Sheet** to record the deal in SQLite.
4. **Historical & Year Simulation (`/historical`):** Evaluate archived seasons (`2000`–`2017`) with error deltas against ICRISAT ground truth, or enter past/future years (`1950`–`2100`) to simulate climatological conditions and filter the 198-row archive below.
5. **Explainable AI (`/xai`) & Benchmarks (`/comparison`):** Select any district-year pair on `/xai` to inspect positive/negative TreeSHAP catalysts, or open `/comparison` for MAE/RMSE/R²/MAPE comparisons.
6. **Database Explorer (`/database`):** Switch among all 7 SQLite tables, filter rows by keyword, and verify confirmed deals stored in `confirmed_offtake_deals`.

---

## 12. Testing Instructions

Run the complete verification suites from the repository root (using your active Python environment, e.g., `./mac_venv/bin/python` or `.venv/bin/python`):

```bash
# 1. Frontend templates, static assets, marketplace JSON, and route render checks
python tests/test_frontend.py

# 2. End-to-end Flask test-client route & error-page smoke tests
python tests/test_routes.py

# 3. Full unittest suite (backend APIs, SQLite schema/repositories/transactions, ML inference/XAI)
python -m unittest discover -s tests -p "test_*.py"
```

Verified suite coverage includes `29` `unittest` cases across [tests/test_backend.py](tests/test_backend.py), [tests/test_database.py](tests/test_database.py), and [tests/test_ml.py](tests/test_ml.py), plus the standalone checks in [tests/test_frontend.py](tests/test_frontend.py) and [tests/test_routes.py](tests/test_routes.py).

---

## 13. Deployment Information

- **Live Deployment:** [https://shell-biomass.onrender.com](https://shell-biomass.onrender.com) (hosted on Render behind Cloudflare TLS, verified returning `HTTP/2 200`).
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:**
  ```bash
  PYTHONPATH=02_BACKEND gunicorn APP:app --bind 0.0.0.0:$PORT --workers 1 --threads 4 --timeout 120
  ```
- **Supported Environment Variables:**
  - `PORT` / `HOST`: Listening bind address and port (set automatically by Render).
  - `FLASK_ENV`: Set to `production` to select `ProductionConfig`.
  - `SECRET_KEY`: Flask session secret key (falls back to a per-process ephemeral random hex key if unset).
  - `DATABASE_PATH`: Optional custom filesystem path for `groundnut_biomass.db`.
- **Search Verification:** Google Search Console verification tag is preserved in [01_FRONTEND/templates/base.html](01_FRONTEND/templates/base.html).
- **Note on Render Free Cold Starts & Persistence:** Free-tier instances sleep during inactivity (`~15–45s` cold start) and use an ephemeral filesystem unless backed by external/persistent storage for runtime SQLite deal writes.

---

## 14. Research Documents, Figures & Outputs

- **Reports & Derivations ([docs/](docs/)):**
  - `AI-Based_Estimation_of_Post-Harvest_Groundnut_Shell_Biomass_Capstone_Report.pdf` / `.docx`
  - `AI-Based_Estimation_of_Post-Harvest_Groundnut_Shell_Biomass_IEEE.pdf` / `.docx`
  - `Groundnut_Biomass_Mathematical_Formulas_and_Calculations.docx`
- **Charts ([figures/](figures/)):** `model_comparison_metrics.png`, `ablation_r2_comparison.png`, `random_forest_feature_importance.png`, `shap_summary_plot.png`, `xai_global_feature_importance.png`, `xai_local_district_explanation.png`, `fig6_web_dashboard_composite.png`.
- **Tabular Artifacts ([outputs/](outputs/)):** `model_comparison_results.csv`, `ablation_study_results.csv`, `shap_detailed_analysis.csv`, `shap_feature_importance.csv`, `random_forest_feature_importance.csv`, `district_biomass_utilization_summary.csv`, `district_industry_profit_summary.csv`.

---

## 15. Limitations & Future Enhancements

- **Derived Ground Truth Ratio:** Shell biomass target values rely on a uniform literature pod-to-shell ratio (`0.20` during target preparation) rather than direct cultivar-specific shell weighing across every district.
- **Historical Training Window (`2000`–`2017`):** Model training covers 18 cropping seasons across 11 Andhra Pradesh districts (`198` observations); out-of-range year simulations extrapolate from historical district climatology rather than live seasonal satellite feeds.
- **Deterministic Distance & Pricing Assumptions:** Industrial buyer coordinates, capacity estimates, freight tariffs, and coal prices represent curated corridor benchmarks rather than live commodity or routing API feeds.
- **Planned Future Enhancements:** Live seasonal MODIS/NASA POWER ingestion hooks, cultivar-adjusted shell-to-pod calibration factors, and external persistent database hosting for multi-user deal tracking.

---

## 16. License & Acknowledgements

- **License:** No repository `LICENSE` file is currently included in the project root. Please consult the repository owner before redistributing or modifying the codebase outside authorized academic or evaluation use.
- **Data & Open-Source Acknowledgements:**
  - **ICRISAT District Level Database (DLD)** for historical district crop area, production, and yield records.
  - **NASA Langley Research Center (LaRC) POWER Project** for agro-climatological temperature, humidity, precipitation, and root-zone soil wetness telemetry.
  - **NASA / USGS & ORNL DAAC MODIS Terra (`MOD13Q1`)** for 250m vegetation indices (`NDVI`, `EVI`).
  - Built with `Flask`, `scikit-learn`, `XGBoost`, `SHAP`, `pandas`, and `SQLite`.
