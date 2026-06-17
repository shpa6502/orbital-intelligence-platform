## May 29, 2026 Session 1

### Work completed
- Created the initial project directory structure for the Satellite Maneuver Detection & Conjunction Risk Intelligence Platform.
- Added folders for raw data, processed data, external data, notebooks, source code modules, app files, and report figures.
- Added `.gitkeep` files so Git can track empty project directories.
- Committed the initialized project structure to Git.
- Pushed the commit to the GitHub repository.

### Concept applied
**Separation of Concerns**

The project was divided into separate folders based on responsibility:

- `data/raw/` stores original downloaded API data.
- `data/processed/` stores cleaned and transformed data.
- `data/external/` stores outside reference data if needed later.
- `notebooks/` stores exploratory analysis.
- `src/ingestion/` handles data collection.
- `src/cleaning/` handles validation and cleaning.
- `src/features/` handles feature engineering.
- `src/models/` handles anomaly detection models.
- `src/risk/` handles risk scoring logic.
- `src/visualization/` handles plots and visual summaries.
- `app/` will contain the Streamlit dashboard.
- `reports/figures/` stores generated figures for the final report.

### Why this matters
This structure makes the project easier to grow without becoming messy. Since the project includes ingestion, cleaning, feature engineering, anomaly detection, risk scoring, visualization, and dashboard deployment, each part needs its own clear location.

This also supports modular development. Each stage of the pipeline can be built, tested, and improved separately.

### Problem faced
The first commit showed `nothing to commit` because Git does not track empty folders by default.

### Fix / decision
Added `.gitkeep` files inside each empty folder. This allowed Git to track the intended directory structure before actual code or data files were added.

### Git evidence
- Commit message: `chore: initialize pipeline project structure`
- Commit hash: `44830e8`
- Branch: `main`
- Push result: successfully pushed to GitHub

### Files changed
- `app/.gitkeep`
- `data/external/.gitkeep`
- `data/processed/.gitkeep`
- `data/raw/.gitkeep`
- `notebooks/.gitkeep`
- `reports/figures/.gitkeep`
- `src/cleaning/.gitkeep`
- `src/features/.gitkeep`
- `src/ingestion/.gitkeep`
- `src/models/.gitkeep`
- `src/risk/.gitkeep`
- `src/visualization/.gitkeep`

## May 29, 2026 — Session 2

### Work Completed
- Created the first data ingestion script: `src/ingestion/fetch_tle.py`
- Connected the project to the CelesTrak GP JSON API
- Downloaded live satellite data for the `active` group
- Saved the raw API response into `data/raw/`
- Printed a sample satellite record to verify the API response structure
- Committed and pushed the ingestion script to GitHub

### Data Retrieved
| Field | Value |
|---|---|
| Source | CelesTrak GP JSON API |
| Group | `active` |
| Objects received | `15507` |
| Saved file | `data/raw/tle_active_20260529_165859.json` |
| Sample object | `CALSPHERE 1` |
| NORAD ID | `900` |
| Epoch | `2026-05-29T11:36:33.828768` |
| Inclination | `90.2238` |
| Eccentricity | `0.002647` |

### Concept Applied: Data Ingestion

This session implemented the first stage of the data pipeline: collecting raw data from an external API.

The script separates data collection from later cleaning and modeling steps. It only fetches and stores the original API response. No transformation is applied at this stage.

### Why This Matters

Saving raw data first creates a reproducible starting point. If cleaning, feature engineering, or model outputs later look wrong, the original downloaded data can be checked again.

This also follows good pipeline design: ingestion should collect data, cleaning should validate data, and modeling should use processed data.

### Problem Encountered

An SSL certificate error appeared earlier:

```text
certificate has expired (_ssl.c:1032)
```
### Fix / Decision

The script was rerun inside the project virtual environment using:

```powershell
& ".venv\Scripts\python.exe" src/ingestion/fetch_tle.py
```

The request succeeded, confirming that the earlier issue was environment-related rather than a logic error in the ingestion script.

### Git Record

| Field | Value |
|---|---|
| Commit | `feat: add TLE ingestion script for CelesTrak GP JSON API` |
| Hash | `c9eb3d7` |
| Branch | `main` |
| Status | Pushed successfully |

### Files Changed
- `src/ingestion/fetch_tle.py`

### Output Generated
- `data/raw/tle_active_20260529_165859.json`

### Next Step
Build `src/cleaning/clean_tle.py` to load the raw JSON file, validate required orbital fields, convert it into a clean pandas DataFrame, and save the cleaned output into `data/processed/`.

### Git Ignore Decision

Generated data files should not be committed to Git because they can become large and can be recreated by rerunning the pipeline.

To keep the repository clean, a `.gitignore` rule was added for generated data outputs:

```text
data/raw/*.json
data/processed/*.csv
data/processed/*.parquet
```

The raw JSON file was checked with git rm --cached, but Git returned:

fatal: pathspec 'data/raw/tle_active_20260529_165859.json' did not match any files

This confirmed that the raw data file had not been committed. No cleanup was needed.

## May 29, 2026 — Session 3

### Work Completed
- Created `src/cleaning/clean_tle.py`
- Loaded the latest raw CelesTrak JSON file from `data/raw/`
- Converted the raw JSON into a pandas DataFrame
- Validated required fields
- Converted orbital numeric fields into numeric types
- Parsed `EPOCH` into datetime format
- Applied basic orbital range checks
- Saved cleaned data into `data/processed/`

### Result
- Raw records loaded: `15,507`
- Records after null validation: `15,507`
- Records after numeric type validation: `15,507`
- Records after epoch validation: `15,507`
- Records after range validation: `15,507`
- Final cleaned shape: `(15507, 17)`
- Zero records dropped — CelesTrak GP data is well-maintained
- Validation confirmed: inclination 0–180°, eccentricity 0–1, mean motion > 0
- Saved file: `data/processed/clean_active_20260529_213814.csv`

### Concept Applied: Data Cleaning
The cleaning stage converts raw API output into a structured tabular dataset. It checks required fields, validates numeric columns, parses timestamps, and removes invalid orbital records.

### Concept Applied: Data Validation
The script verifies that key orbital fields are present and physically reasonable before feature engineering. This prevents bad records from contaminating downstream calculations.

### Engineering Decision
The script loads the most recent raw file automatically using a timestamped filename pattern. This keeps the pipeline simple while preserving raw historical downloads.

### Pipeline Stage
```text
data/raw/tle_active_20260529_165859.json
        ↓
src/cleaning/clean_tle.py
        ↓
data/processed/clean_active_20260529_213814.csv
```
## May 31, 2026 — Session 4

### Work Completed

* Created the orbital feature engineering script: `src/features/build_orbital_features.py`
* Loaded the latest cleaned satellite dataset from `data/processed/`
* Derived physics-informed orbital features from the GP dataset
* Calculated orbital period from mean motion
* Estimated semi-major axis using Kepler-based orbital mechanics
* Estimated satellite altitude above Earth
* Classified satellites into orbit bands (LEO, MEO, GEO, HEO)
* Calculated epoch age in hours
* Estimated perigee and apogee altitude
* Saved the engineered feature dataset to `data/processed/`
* Committed and pushed the feature engineering script to GitHub

### Features Generated

| Feature            | Purpose                           |
| ------------------ | --------------------------------- |
| ORBITAL_PERIOD_MIN | Time required for one orbit       |
| SEMI_MAJOR_AXIS_KM | Estimated average orbital radius  |
| ALTITUDE_KM        | Estimated altitude above Earth    |
| ORBIT_BAND         | Orbit classification              |
| EPOCH_AGE_HOURS    | Data freshness metric             |
| PERIGEE_KM         | Closest orbital point to Earth    |
| APOGEE_KM          | Farthest orbital point from Earth |

### Concept Applied: Feature Engineering

Feature engineering transforms raw orbital measurements into more informative variables for downstream analysis.

Instead of using only the original GP fields, additional orbital properties were derived using physics relationships. These features will later support anomaly detection, maneuver identification, and conjunction-risk analysis.

### Why This Matters

Raw orbital elements are useful, but derived features are often easier to interpret and more meaningful for machine learning models.

For example:

* Mean motion becomes orbital period.
* Mean motion can be converted into an altitude estimate.
* Altitude can be used to classify orbit bands.
* Epoch timestamps can be converted into record age.

These engineered features provide more context than the raw measurements alone.

### Problem Encountered

The script failed when calculating epoch age because the `EPOCH` column was loaded from CSV as a string rather than a datetime object.

Initial error:

```text
TypeError: unsupported operand type(s) for -: 'Timestamp' and 'str'
```

After converting the column using `pd.to_datetime()`, a second issue appeared because the dataset contained mixed timestamp formats.

### Fix / Decision

The `EPOCH` column was converted using:

```python
df["EPOCH"] = pd.to_datetime(df["EPOCH"], utc=True, format="mixed")
```

This successfully handled timestamps with and without microseconds.

### Results

| Metric            | Value  |
| ----------------- | ------ |
| Records Processed | 15,507 |
| LEO Objects       | 14,703 |
| GEO Objects       | 563    |
| MEO Objects       | 218    |
| HEO Objects       | 23     |

Generated output:

```text
data/processed/features_active_20260530_161611.csv
```

### Interpretation

Most active tracked objects in the dataset are located in Low Earth Orbit (LEO). This is expected because many modern communication, Earth observation, and research satellites operate in LEO.

### Git Record

| Field  | Value                                  |
| ------ | -------------------------------------- |
| Commit | `feat: build orbital physics features` |
| Hash   | `9784a72`                              |
| Branch | `main`                                 |
| Status | Pushed successfully                    |

### Files Changed

* `src/features/build_orbital_features.py`

### Next Step

Perform exploratory data analysis (EDA) on the engineered dataset and investigate:

* orbit band distribution
* altitude distribution
* mean motion distribution
* eccentricity distribution
* BSTAR drag characteristics

## May 31, 2026 — Session 5

### Work Completed

* Created the visualization script: `src/visualization/orbit_band_summary.py`
* Loaded the latest engineered feature dataset from `data/processed/`
* Generated exploratory data analysis (EDA) visualizations
* Created an orbit band distribution chart
* Created a Low Earth Orbit (LEO) altitude histogram
* Saved generated figures to `reports/figures/`
* Verified orbit band counts against the feature engineering output

### Visualizations Generated

| Visualization           | Purpose                                                   |
| ----------------------- | --------------------------------------------------------- |
| Orbit Band Distribution | Shows the number of satellites in each orbit category     |
| LEO Altitude Histogram  | Shows altitude distribution of Low Earth Orbit satellites |

### Concept Applied: Exploratory Data Analysis (EDA)

EDA is performed before machine learning to understand the structure and characteristics of the data.

Rather than immediately building anomaly detection models, the engineered features were first visualized to verify that the results were physically reasonable and consistent with expectations.

### Why This Matters

Visualization helps identify:

* unusual distributions
* data quality problems
* feature engineering mistakes
* unexpected patterns

Performing EDA before modeling reduces the risk of building models on incorrect or misunderstood data.

### Results

Orbit band distribution:

```text
LEO    14703
GEO      563
MEO      218
HEO       23
```

Generated figures:

```text
reports/figures/orbit_band_distribution.png
reports/figures/leo_altitude_histogram.png
```

### Interpretation

The visualization confirmed that the active satellite population is heavily concentrated in Low Earth Orbit.

Approximately 94.8% of all active tracked objects in the dataset belong to the LEO category.

This observation supports the importance of conjunction-risk analysis in crowded LEO environments.

### Git Record

| Field  | Value                                     |
| ------ | ----------------------------------------- |
| Commit | `feat: add orbit band EDA visualizations` |
| Branch | `main`                                    |
| Status | Pushed successfully                       |

### Files Changed

* `src/visualization/orbit_band_summary.py`
* `reports/figures/orbit_band_distribution.png`
* `reports/figures/leo_altitude_histogram.png`

### Next Step

Develop the anomaly detection pipeline using engineered orbital features.

The first model will use Isolation Forest to identify satellites with unusual orbital characteristics and potential maneuver behavior.

## May 31, 2026 — Session 6

### Work Completed

* Created the anomaly detection script: `src/models/anomaly_detection.py`
* Loaded the latest engineered feature dataset from `data/processed/`
* Selected physics-informed orbital features for anomaly detection
* Applied an unsupervised Isolation Forest model
* Added anomaly scores, anomaly flags, percentile ranking, severity labels, and reason codes
* Printed the top 15 most anomalous satellite records
* Saved anomaly results to `data/processed/`

### Model Used

Isolation Forest was selected as the first anomaly detection model.

This model is appropriate for the current stage because the dataset has:

* no maneuver labels
* one engineered orbital snapshot
* tabular numeric orbital features
* no long-term drift history yet

### Features Used

The model used the following features:

* `MEAN_MOTION`
* `ECCENTRICITY`
* `INCLINATION`
* `BSTAR`
* `ORBITAL_PERIOD_MIN`
* `ALTITUDE_KM`
* `PERIGEE_KM`
* `APOGEE_KM`
* `EPOCH_AGE_HOURS`

### Concept Applied: Unsupervised Anomaly Detection

Unsupervised anomaly detection is used when there are no labeled examples of normal and abnormal behavior.

Instead of learning from known maneuver labels, the model identifies objects with unusual combinations of orbital features.

This makes the model a baseline anomaly detector rather than a confirmed maneuver classifier.

### Why This Matters

The anomaly detection stage begins the transition from descriptive analytics to decision-support analytics.

At this stage, the model does not prove that a satellite maneuver occurred. Instead, it identifies orbital outliers that may deserve further investigation.

This is an important distinction because unusual orbital features can come from:

* high eccentricity
* unusual altitude
* high drag values
* stale orbital epochs
* uncommon orbit types

### Results

The model processed:

```text
15,507 satellite records
```

Anomalies detected:

```text
311 / 15,507
```

Anomaly rate:

```text
2.01%
```

This matches the configured `contamination=0.02` setting.

### Top Anomaly Pattern Observed

The most anomalous objects were mainly satellites with high eccentricity, high altitude, stale epoch values, or unusual orbit geometry.

Examples from the top anomaly list included:

* `IMAGE`
* `PROBA-3 OSC`
* `THEMIS D`
* `ASBM-2`
* `CLUSTER II-FM8 (TANGO)`

### Output Generated

```text
data/processed/anomalies_active_20260531_155507.csv
```

This output is ignored by Git because it is a generated pipeline artifact and can be recreated by rerunning the model script.

### Files Changed

* `src/models/anomaly_detection.py`

### Interpretation

The first anomaly detection model identifies physics-based orbital outliers, not confirmed maneuvers.

The result is useful as a candidate review system. Future improvements will require multiple time snapshots so that drift-based features can detect actual orbital changes over time.

### Next Step

Build the next stage of the pipeline: risk scoring.

The risk scoring stage should combine:

* anomaly flag
* orbit band
* orbital density
* altitude
* eccentricity
* epoch age

to create a simplified conjunction-risk proxy score.

## May 31, 2026 — Session 7

### Work Completed

* Created the risk scoring script: `src/risk/conjunction_risk_score.py`
* Loaded anomaly detection results from the previous pipeline stage
* Designed a weighted conjunction-risk proxy scoring framework
* Computed risk component scores for each satellite
* Generated overall conjunction risk scores
* Assigned risk tiers to all satellites
* Ranked satellites by estimated conjunction risk
* Saved risk scoring results to `data/processed/`

### Risk Components

The conjunction risk score combines multiple factors:

| Component            | Purpose                                                                |
| -------------------- | ---------------------------------------------------------------------- |
| Orbit Crowding       | Measures how crowded the satellite's orbit band is                     |
| Eccentricity Risk    | Higher eccentricity sweeps through larger altitude ranges              |
| Low Perigee Risk     | Lower perigee often corresponds to denser orbital environments         |
| Epoch Uncertainty    | Older orbital records increase positional uncertainty                  |
| Anomaly Contribution | Satellites flagged by anomaly detection receive additional risk weight |

### Concept Applied: Risk Scoring

A risk score is a decision-support metric that combines several contributing factors into a single interpretable value.

The purpose is not to predict collisions directly, but to rank satellites according to conditions associated with increased conjunction risk.

### Why This Matters

Raw anomaly scores are difficult to interpret on their own.

Risk scoring transforms multiple orbital characteristics into a single ranking system that can be used to prioritize satellites for review.

This approach is commonly used in operational analytics systems where limited attention must be focused on the highest-risk cases.

### Results

The risk scoring pipeline processed:

```text
15,507 satellite records
```

Risk tier distribution:

```text
MEDIUM    12315
HIGH       2630
LOW         562
```

### Key Observation

Several spacecraft associated with the Chinese Space Station system received nearly identical risk scores:

* CSS (WENTIAN)
* TIANZHOU-10
* SHENZHOU-23

These spacecraft share nearly identical orbital parameters and therefore received nearly identical risk scores.

This indicates that the scoring framework is responding consistently to similar orbital conditions.

### Output Generated

```text
data/processed/risk_active_20260531_161558.csv
```

This file is generated automatically by the pipeline and can be recreated by rerunning the risk scoring script.

### Files Changed

* `src/risk/conjunction_risk_score.py`

### Interpretation

The current system produces a conjunction-risk proxy score rather than a true collision probability.

The score is intended to identify satellites operating under conditions associated with elevated risk, including crowded orbital environments, unusual orbital geometry, stale orbital data, and anomalous behavior.

### Limitation

The current version uses a single orbital snapshot.

A future version could improve accuracy by incorporating historical orbital records, drift features, and time-series analysis.

### Next Step

Build the Streamlit dashboard to expose:

* Object Search
* Top Risk Satellites
* Anomaly Table
* Orbit Band Distribution
* Risk Tier Distribution
* LEO Altitude Analysis

through an interactive user interface.

## June 17, 2026 — Session 8

### Work Completed

* Created the Streamlit dashboard: `app/streamlit_app.py`
* Loaded the latest conjunction-risk output from `data/processed/`
* Built an interactive dashboard around the completed backend pipeline
* Organized the dashboard into three main pages:
  * Overview
  * Risk Ranking
  * Satellite Search
* Added dashboard controls for filtering satellite records
* Added filters for risk tier, orbit band, anomaly status, and altitude range
* Added summary metrics for total records, filtered records, high-risk objects, and anomaly count
* Added a 3D orbit environment visualization using Plotly
* Added orbit band distribution visualization
* Added risk tier distribution visualization
* Added Low Earth Orbit altitude analysis
* Added top-risk satellite ranking table
* Added anomaly review table
* Added object search by satellite name or NORAD catalog ID
* Added a selected satellite profile view
* Updated Streamlit chart/table display parameters to avoid deprecated `use_container_width=True`

### Dashboard Pages

| Page | Purpose |
| ---- | ------- |
| Overview | Summarizes the current orbital environment using record counts, distributions, LEO altitude analysis, and a 3D orbit view |
| Risk Ranking | Ranks satellites by conjunction-risk proxy score and shows anomaly detection results |
| Satellite Search | Allows object lookup by name or NORAD catalog ID and displays a detailed satellite profile |

### Dashboard Features

| Feature | Purpose |
| ------- | ------- |
| Object Search | Find a satellite using object name or NORAD catalog ID |
| Top Risk Satellites | Review objects with the highest conjunction-risk proxy scores |
| Anomaly Table | Inspect satellites flagged by the anomaly detection model |
| Orbit Band Distribution | Show how active tracked objects are distributed across LEO, MEO, GEO, and HEO |
| Risk Tier Distribution | Show how satellites are distributed across LOW, MEDIUM, and HIGH risk categories |
| LEO Altitude Analysis | Analyze altitude patterns in the most crowded orbital region |
| 3D Orbit Environment View | Provide a visual representation of the orbital environment using altitude and orbital geometry |

### Concept Applied: Interactive Decision-Support Dashboard

An interactive dashboard converts backend analytics into a user-facing decision-support tool.

Instead of only producing CSV files and terminal outputs, the system now allows a user to explore satellite risk results visually. This makes the pipeline easier to understand, demonstrate, and evaluate.

The dashboard is built around the main project story:

> Here is the current state of Earth orbit — which regions are crowded, which satellites are behaving unusually, and which objects carry the highest conjunction-risk proxy score.

### Why This Matters

The previous pipeline stages produced useful outputs, but they were mainly script-based and file-based.

The Streamlit dashboard makes the project more complete because it allows users to:

* search for specific satellites
* inspect risk scores
* review anomaly flags
* compare orbit bands
* analyze LEO crowding
* interactively filter the dataset
* visually understand the risk-scoring output

This moves the project from a data processing pipeline toward an operational analytics prototype.

### Results

The dashboard successfully loads the latest risk scoring output matching:

```text
data/processed/risk_active_*.csv

The dashboard was tested locally using:

python -m streamlit run app\streamlit_app.py

The local Streamlit app started successfully and opened in the browser at:

http://localhost:8501
Implementation Details

The dashboard uses:

streamlit for the web interface
pandas for loading and filtering processed satellite data
plotly.express for charts
plotly.graph_objects for the 3D orbit environment view
automatic latest-file detection from data/processed/
automatic column detection for robustness

The app uses the real generated risk scoring output rather than sample or fake data.

Files Changed
app/streamlit_app.py
docs/development_log.md
Interpretation

The dashboard completes the first end-to-end version of the project.

The system now supports the full workflow:

CelesTrak GP data ingestion
→ data cleaning
→ orbital feature engineering
→ exploratory visualization
→ anomaly detection
→ conjunction-risk proxy scoring
→ interactive Streamlit dashboard

The current dashboard does not calculate true collision probability. It visualizes and explains a conjunction-risk proxy score created from orbital crowding, anomaly detection, eccentricity, perigee altitude, and epoch uncertainty.

Limitation

The 3D orbit environment view is an approximate visualization based on available orbital features. It is useful for exploration and presentation, but it is not a full orbital propagator.

The current project still uses a single orbital snapshot. Future versions should incorporate historical orbital records to detect drift, maneuver behavior, and changing risk patterns over time.

Git Record
Field	Value
Commit	feat: add Streamlit satellite risk dashboard
Branch	main
Status	Local commit pending / ready to push
Next Step

Push the dashboard commit to GitHub.

After that, the next major improvement is deployment, either through:

Streamlit Community Cloud
Hugging Face Spaces

Future technical improvements could include:

downloadable filtered result tables
improved 3D orbit rendering
historical drift features
time-series maneuver detection
satellite group filtering such as Starlink, debris, stations, and active payloads
a project README update with dashboard screenshots