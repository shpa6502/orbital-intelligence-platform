from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# =======================================================
# PAGE CONFIG
# =======================================================

st.set_page_config(
    page_title="Satellite Risk Intelligence",
    page_icon="🛰️",
    layout="wide",
)


# =======================================================
# PATHS
# =======================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"


# =======================================================
# HELPER FUNCTIONS
# =======================================================

def find_latest_file(pattern: str) -> Path:
    files = list(PROCESSED_DIR.glob(pattern))

    if not files:
        raise FileNotFoundError(
            f"No file matching '{pattern}' was found in {PROCESSED_DIR}"
        )

    return max(files, key=lambda file: file.stat().st_mtime)


@st.cache_data
def load_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path)


def find_column(df: pd.DataFrame, possible_names: list[str]) -> str | None:
    for name in possible_names:
        if name in df.columns:
            return name
    return None


def existing_columns(df: pd.DataFrame, columns: list[str | None]) -> list[str]:
    return [col for col in columns if col is not None and col in df.columns]


def show_table(df: pd.DataFrame, columns: list[str | None] | None = None):
    if columns:
        cols = existing_columns(df, columns)
        if cols:
            st.dataframe(df[cols], width="stretch", hide_index=True)
        else:
            st.dataframe(df, width="stretch", hide_index=True)
    else:
        st.dataframe(df, width="stretch", hide_index=True)


def normalize_anomaly_flag(series: pd.Series) -> pd.Series:
    return series.astype(str).str.lower().isin(["1", "true", "yes", "anomaly"])


def create_3d_orbit_plot(
    df: pd.DataFrame,
    altitude_col: str,
    inclination_col: str | None,
    raan_col: str | None,
    risk_tier_col: str | None,
    object_name_col: str | None,
    risk_score_col: str | None,
    max_points: int = 1500,
):
    plot_df = df.dropna(subset=[altitude_col]).copy()

    if len(plot_df) > max_points:
        plot_df = plot_df.sample(max_points, random_state=42)

    earth_radius = 6371.0

    altitude = plot_df[altitude_col].astype(float).clip(lower=0)
    radius = earth_radius + altitude

    if inclination_col and inclination_col in plot_df.columns:
        theta = np.radians(plot_df[inclination_col].fillna(0).astype(float))
    else:
        theta = np.random.uniform(0, np.pi, len(plot_df))

    if raan_col and raan_col in plot_df.columns:
        phi = np.radians(plot_df[raan_col].fillna(0).astype(float))
    else:
        phi = np.random.uniform(0, 2 * np.pi, len(plot_df))

    x = radius * np.sin(theta) * np.cos(phi)
    y = radius * np.sin(theta) * np.sin(phi)
    z = radius * np.cos(theta)

    hover_text = []

    for _, row in plot_df.iterrows():
        parts = []

        if object_name_col:
            parts.append(f"Object: {row.get(object_name_col, 'N/A')}")

        parts.append(f"Altitude: {row.get(altitude_col, 'N/A')} km")

        if risk_tier_col:
            parts.append(f"Risk Tier: {row.get(risk_tier_col, 'N/A')}")

        if risk_score_col:
            parts.append(f"Risk Score: {row.get(risk_score_col, 'N/A')}")

        hover_text.append("<br>".join(parts))

    fig = go.Figure()

    # Earth sphere
    u = np.linspace(0, 2 * np.pi, 60)
    v = np.linspace(0, np.pi, 30)

    earth_x = earth_radius * np.outer(np.cos(u), np.sin(v))
    earth_y = earth_radius * np.outer(np.sin(u), np.sin(v))
    earth_z = earth_radius * np.outer(np.ones(np.size(u)), np.cos(v))

    fig.add_trace(
        go.Surface(
            x=earth_x,
            y=earth_y,
            z=earth_z,
            colorscale="Blues",
            opacity=0.65,
            showscale=False,
            name="Earth",
        )
    )

    fig.add_trace(
        go.Scatter3d(
            x=x,
            y=y,
            z=z,
            mode="markers",
            marker=dict(
                size=3,
                color=plot_df[risk_score_col] if risk_score_col else altitude,
                colorscale="Viridis",
                opacity=0.75,
                colorbar=dict(title="Risk Score" if risk_score_col else "Altitude"),
            ),
            text=hover_text,
            hoverinfo="text",
            name="Satellites",
        )
    )

    fig.update_layout(
        title="3D Orbit Environment View",
        height=700,
        scene=dict(
            xaxis_title="X km",
            yaxis_title="Y km",
            zaxis_title="Z km",
            aspectmode="data",
        ),
        margin=dict(l=0, r=0, t=40, b=0),
    )

    return fig


# =======================================================
# LOAD DATA
# =======================================================

st.title("🛰️ Satellite Maneuver Detection & Conjunction Risk Intelligence")
st.caption(
    "A decision-support dashboard for Earth-orbit crowding, satellite anomaly detection, "
    "and conjunction-risk proxy ranking."
)

try:
    risk_file = find_latest_file("risk_active_*.csv")
    df = load_csv(risk_file)
except FileNotFoundError as error:
    st.error(str(error))
    st.stop()


# =======================================================
# COLUMN DETECTION
# =======================================================

object_name_col = find_column(
    df,
    ["OBJECT_NAME", "object_name", "SATELLITE_NAME", "satellite_name"],
)

norad_col = find_column(
    df,
    ["NORAD_CAT_ID", "NORAD_ID", "norad_cat_id", "norad_id"],
)

risk_score_col = find_column(
    df,
    [
        "CONJUNCTION_RISK_SCORE",
        "RISK_SCORE",
        "risk_score",
        "conjunction_risk_score",
    ],
)

risk_tier_col = find_column(
    df,
    ["RISK_TIER", "risk_tier"],
)

anomaly_flag_col = find_column(
    df,
    ["ANOMALY_FLAG", "IS_ANOMALY", "anomaly_flag", "is_anomaly"],
)

anomaly_score_col = find_column(
    df,
    ["ANOMALY_SCORE", "anomaly_score", "ISOLATION_SCORE", "isolation_score"],
)

orbit_band_col = find_column(
    df,
    ["ORBIT_BAND", "orbit_band"],
)

altitude_col = find_column(
    df,
    ["ALTITUDE_KM", "altitude_km"],
)

inclination_col = find_column(
    df,
    ["INCLINATION", "inclination"],
)

raan_col = find_column(
    df,
    ["RA_OF_ASC_NODE", "RAAN", "raan", "ra_of_asc_node"],
)


# =======================================================
# SIDEBAR
# =======================================================

st.sidebar.title("Controls")
st.sidebar.success(f"Loaded: {risk_file.name}")
st.sidebar.write(f"Total records: `{len(df):,}`")

page = st.sidebar.radio(
    "Dashboard Page",
    [
        "Overview",
        "Risk Ranking",
        "Satellite Search",
    ],
)

filtered_df = df.copy()

st.sidebar.divider()
st.sidebar.subheader("Global Filters")

if risk_tier_col:
    risk_tiers = sorted(filtered_df[risk_tier_col].dropna().astype(str).unique().tolist())
    selected_risk_tiers = st.sidebar.multiselect(
        "Risk Tier",
        risk_tiers,
        default=risk_tiers,
    )

    filtered_df = filtered_df[
        filtered_df[risk_tier_col].astype(str).isin(selected_risk_tiers)
    ]

if orbit_band_col:
    orbit_bands = sorted(filtered_df[orbit_band_col].dropna().astype(str).unique().tolist())
    selected_orbit_bands = st.sidebar.multiselect(
        "Orbit Band",
        orbit_bands,
        default=orbit_bands,
    )

    filtered_df = filtered_df[
        filtered_df[orbit_band_col].astype(str).isin(selected_orbit_bands)
    ]

if anomaly_flag_col:
    anomaly_choice = st.sidebar.selectbox(
        "Anomaly Status",
        ["All Objects", "Only Anomalies", "Only Non-Anomalies"],
    )

    anomaly_bool = normalize_anomaly_flag(filtered_df[anomaly_flag_col])

    if anomaly_choice == "Only Anomalies":
        filtered_df = filtered_df[anomaly_bool]
    elif anomaly_choice == "Only Non-Anomalies":
        filtered_df = filtered_df[~anomaly_bool]

if altitude_col:
    altitude_numeric = pd.to_numeric(filtered_df[altitude_col], errors="coerce")
    min_alt = float(altitude_numeric.min())
    max_alt = float(altitude_numeric.max())

    altitude_range = st.sidebar.slider(
        "Altitude Range km",
        min_value=min_alt,
        max_value=max_alt,
        value=(min_alt, max_alt),
    )

    filtered_df = filtered_df[
        (pd.to_numeric(filtered_df[altitude_col], errors="coerce") >= altitude_range[0])
        & (pd.to_numeric(filtered_df[altitude_col], errors="coerce") <= altitude_range[1])
    ]


# =======================================================
# COMMON METRICS
# =======================================================

def show_metrics(active_df: pd.DataFrame):
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.metric("Total Records", f"{len(df):,}")

    with col2:
        st.metric("Filtered Records", f"{len(active_df):,}")

    with col3:
        if risk_tier_col:
            high_count = (df[risk_tier_col].astype(str) == "HIGH").sum()
            st.metric("High Risk Objects", f"{high_count:,}")
        else:
            st.metric("High Risk Objects", "N/A")

    with col4:
        if anomaly_flag_col:
            anomaly_count = normalize_anomaly_flag(df[anomaly_flag_col]).sum()
            st.metric("Anomalies Flagged", f"{anomaly_count:,}")
        else:
            st.metric("Anomalies Flagged", "N/A")


# =======================================================
# PAGE 1: OVERVIEW
# =======================================================

if page == "Overview":
    st.header("Overview")
    st.write(
        "This page summarizes the current orbital environment: how objects are distributed "
        "across orbit bands, how risk tiers are distributed, and how LEO altitude density looks."
    )

    show_metrics(filtered_df)
    st.divider()

    # 3D globe
    st.subheader("3D Orbit Environment")

    if altitude_col:
        max_points = st.slider(
            "Maximum objects shown in 3D view",
            min_value=200,
            max_value=5000,
            value=1500,
            step=100,
        )

        fig_globe = create_3d_orbit_plot(
            filtered_df,
            altitude_col=altitude_col,
            inclination_col=inclination_col,
            raan_col=raan_col,
            risk_tier_col=risk_tier_col,
            object_name_col=object_name_col,
            risk_score_col=risk_score_col,
            max_points=max_points,
        )

        st.plotly_chart(fig_globe, width="stretch")
    else:
        st.warning("Altitude column was not found, so the 3D orbit view cannot be generated.")

    st.divider()

    chart_col1, chart_col2 = st.columns(2)

    # Orbit band distribution
    with chart_col1:
        st.subheader("Orbit Band Distribution")

        if orbit_band_col:
            orbit_counts = (
                filtered_df[orbit_band_col]
                .astype(str)
                .value_counts()
                .reset_index()
            )
            orbit_counts.columns = ["Orbit Band", "Count"]

            fig_orbit = px.bar(
                orbit_counts,
                x="Orbit Band",
                y="Count",
                title="Satellite Count by Orbit Band",
            )
            st.plotly_chart(fig_orbit, width="stretch")
            show_table(orbit_counts)
        else:
            st.warning("Orbit band column was not found.")

    # Risk tier distribution
    with chart_col2:
        st.subheader("Risk Tier Distribution")

        if risk_tier_col:
            risk_counts = (
                filtered_df[risk_tier_col]
                .astype(str)
                .value_counts()
                .reset_index()
            )
            risk_counts.columns = ["Risk Tier", "Count"]

            fig_risk = px.bar(
                risk_counts,
                x="Risk Tier",
                y="Count",
                title="Satellite Count by Risk Tier",
            )
            st.plotly_chart(fig_risk, width="stretch")
            show_table(risk_counts)
        else:
            st.warning("Risk tier column was not found.")

    st.divider()

    # LEO altitude analysis
    st.subheader("LEO Altitude Analysis")

    if orbit_band_col and altitude_col:
        leo_df = filtered_df[
            filtered_df[orbit_band_col].astype(str).str.upper().str.contains("LEO", na=False)
        ].copy()

        st.write(f"LEO satellite records in current filter: `{len(leo_df):,}`")

        if leo_df.empty:
            st.info("No LEO records found for current filters.")
        else:
            leo_col1, leo_col2, leo_col3, leo_col4 = st.columns(4)

            leo_altitude = pd.to_numeric(leo_df[altitude_col], errors="coerce")

            with leo_col1:
                st.metric("LEO Objects", f"{len(leo_df):,}")

            with leo_col2:
                st.metric("Average LEO Altitude", f"{leo_altitude.mean():.2f} km")

            with leo_col3:
                st.metric("Lowest LEO Altitude", f"{leo_altitude.min():.2f} km")

            with leo_col4:
                st.metric("Highest LEO Altitude", f"{leo_altitude.max():.2f} km")

            leo_chart_col1, leo_chart_col2 = st.columns(2)

            with leo_chart_col1:
                fig_leo_hist = px.histogram(
                    leo_df,
                    x=altitude_col,
                    nbins=60,
                    title="LEO Altitude Distribution",
                )
                st.plotly_chart(fig_leo_hist, width="stretch")

            with leo_chart_col2:
                if risk_score_col:
                    fig_leo_scatter = px.scatter(
                        leo_df,
                        x=altitude_col,
                        y=risk_score_col,
                        color=risk_tier_col if risk_tier_col else None,
                        hover_name=object_name_col if object_name_col else None,
                        title="LEO Altitude vs Risk Score",
                    )
                    st.plotly_chart(fig_leo_scatter, width="stretch")
                else:
                    st.info("Risk score column not found for LEO scatter plot.")

            leo_columns = [
                object_name_col,
                norad_col,
                altitude_col,
                risk_score_col,
                risk_tier_col,
                anomaly_flag_col,
                anomaly_score_col,
                "MEAN_MOTION",
                "ECCENTRICITY",
                "INCLINATION",
            ]

            show_table(
                leo_df.sort_values(altitude_col, ascending=True),
                leo_columns,
            )
    else:
        st.warning("ORBIT_BAND and ALTITUDE_KM columns are required for LEO analysis.")


# =======================================================
# PAGE 2: RISK RANKING
# =======================================================

elif page == "Risk Ranking":
    st.header("Risk Ranking")
    st.write(
        "This page ranks satellites by conjunction-risk proxy score and shows anomalous objects "
        "that may deserve closer review."
    )

    show_metrics(filtered_df)
    st.divider()

    st.subheader("Top Risk Satellites")

    if risk_score_col:
        top_n = st.slider(
            "Number of top-risk objects",
            min_value=10,
            max_value=200,
            value=50,
            step=10,
        )

        top_risk_df = filtered_df.sort_values(
            risk_score_col,
            ascending=False,
        ).head(top_n)

        top_risk_columns = [
            object_name_col,
            norad_col,
            risk_score_col,
            risk_tier_col,
            anomaly_flag_col,
            anomaly_score_col,
            orbit_band_col,
            altitude_col,
            "PERIGEE_KM",
            "APOGEE_KM",
            "MEAN_MOTION",
            "ECCENTRICITY",
            "INCLINATION",
            "BSTAR",
            "EPOCH_AGE_HOURS",
        ]

        show_table(top_risk_df, top_risk_columns)

        if object_name_col:
            fig_top = px.bar(
                top_risk_df.sort_values(risk_score_col),
                x=risk_score_col,
                y=object_name_col,
                color=risk_tier_col if risk_tier_col else None,
                orientation="h",
                title="Top Objects by Conjunction-Risk Proxy Score",
            )
            st.plotly_chart(fig_top, width="stretch")
    else:
        st.warning("Risk score column was not found.")

    st.divider()

    st.subheader("Anomaly Table")

    if anomaly_flag_col:
        anomaly_bool = normalize_anomaly_flag(filtered_df[anomaly_flag_col])
        anomaly_df = filtered_df[anomaly_bool].copy()

        st.write(f"Anomaly records in current filter: `{len(anomaly_df):,}`")

        anomaly_columns = [
            object_name_col,
            norad_col,
            anomaly_flag_col,
            anomaly_score_col,
            risk_score_col,
            risk_tier_col,
            orbit_band_col,
            altitude_col,
            "MEAN_MOTION",
            "ECCENTRICITY",
            "INCLINATION",
            "BSTAR",
            "EPOCH_AGE_HOURS",
        ]

        if risk_score_col:
            anomaly_df = anomaly_df.sort_values(risk_score_col, ascending=False)

        show_table(anomaly_df, anomaly_columns)

        if anomaly_score_col:
            fig_anomaly = px.histogram(
                anomaly_df,
                x=anomaly_score_col,
                nbins=50,
                title="Anomaly Score Distribution",
            )
            st.plotly_chart(fig_anomaly, width="stretch")
    else:
        st.warning("Anomaly flag column was not found.")


# =======================================================
# PAGE 3: SATELLITE SEARCH
# =======================================================

elif page == "Satellite Search":
    st.header("Satellite Search")
    st.write(
        "Search for a satellite by object name or NORAD catalog ID to inspect its orbital profile, "
        "anomaly status, and conjunction-risk proxy score."
    )

    search_query = st.text_input(
        "Search object name or NORAD catalog ID",
        placeholder="Example: STARLINK, CSS, TIANZHOU, SHENZHOU, 25544",
    )

    max_results = st.number_input(
        "Maximum search results",
        min_value=10,
        max_value=1000,
        value=100,
        step=10,
    )

    if search_query:
        query = search_query.strip().lower()

        mask = pd.Series(False, index=filtered_df.index)

        if object_name_col:
            mask = mask | filtered_df[object_name_col].astype(str).str.lower().str.contains(
                query,
                na=False,
            )

        if norad_col:
            mask = mask | filtered_df[norad_col].astype(str).str.lower().str.contains(
                query,
                na=False,
            )

        result_df = filtered_df[mask].head(max_results).copy()

        st.write(f"Found `{len(result_df):,}` matching records.")

        result_columns = [
            object_name_col,
            norad_col,
            risk_score_col,
            risk_tier_col,
            anomaly_flag_col,
            anomaly_score_col,
            orbit_band_col,
            altitude_col,
            "PERIGEE_KM",
            "APOGEE_KM",
            "ORBITAL_PERIOD_MIN",
            "MEAN_MOTION",
            "ECCENTRICITY",
            "INCLINATION",
            "RA_OF_ASC_NODE",
            "ARG_OF_PERICENTER",
            "MEAN_ANOMALY",
            "BSTAR",
            "EPOCH_AGE_HOURS",
        ]

        show_table(result_df, result_columns)

        st.divider()

        if len(result_df) > 0:
            st.subheader("Selected Satellite Profile")

            label_options = []

            for idx, row in result_df.iterrows():
                name = row.get(object_name_col, "Unknown") if object_name_col else "Unknown"
                norad = row.get(norad_col, "N/A") if norad_col else "N/A"
                label_options.append((idx, f"{name} | NORAD {norad}"))

            selected_label = st.selectbox(
                "Choose a satellite",
                options=label_options,
                format_func=lambda item: item[1],
            )

            selected_row = result_df.loc[selected_label[0]]

            profile_col1, profile_col2, profile_col3 = st.columns(3)

            with profile_col1:
                st.metric(
                    "Risk Score",
                    selected_row.get(risk_score_col, "N/A") if risk_score_col else "N/A",
                )

            with profile_col2:
                st.metric(
                    "Risk Tier",
                    selected_row.get(risk_tier_col, "N/A") if risk_tier_col else "N/A",
                )

            with profile_col3:
                st.metric(
                    "Anomaly Flag",
                    selected_row.get(anomaly_flag_col, "N/A") if anomaly_flag_col else "N/A",
                )

            profile_data = {
                "Field": [],
                "Value": [],
            }

            profile_fields = [
                object_name_col,
                norad_col,
                orbit_band_col,
                altitude_col,
                "PERIGEE_KM",
                "APOGEE_KM",
                "ORBITAL_PERIOD_MIN",
                "MEAN_MOTION",
                "ECCENTRICITY",
                "INCLINATION",
                "RA_OF_ASC_NODE",
                "ARG_OF_PERICENTER",
                "MEAN_ANOMALY",
                "BSTAR",
                "EPOCH_AGE_HOURS",
                anomaly_score_col,
                anomaly_flag_col,
                risk_score_col,
                risk_tier_col,
            ]

            for field in profile_fields:
                if field and field in selected_row.index:
                    profile_data["Field"].append(field)
                    profile_data["Value"].append(selected_row[field])

            profile_df = pd.DataFrame(profile_data)
            show_table(profile_df)

            if altitude_col and risk_score_col and len(result_df) > 1:
                fig_search = px.scatter(
                    result_df,
                    x=altitude_col,
                    y=risk_score_col,
                    color=risk_tier_col if risk_tier_col else None,
                    hover_name=object_name_col if object_name_col else None,
                    title="Search Results: Altitude vs Risk Score",
                )
                st.plotly_chart(fig_search, width="stretch")

    else:
        st.info("Enter a satellite name or NORAD catalog ID to search.")


# =======================================================
# FOOTER
# =======================================================

st.divider()

st.caption(
    "Note: This dashboard reports a conjunction-risk proxy score. It does not calculate true "
    "collision probability. The score is intended for ranking and decision-support using orbital "
    "crowding, anomaly signals, stale orbital data, and orbital geometry."
)