import glob
import os
from datetime import datetime, timezone

import numpy as np
import pandas as pd


RISK_FEATURES = [
    "RISK_CROWDING",
    "RISK_ECCENTRICITY",
    "RISK_LOW_PERIGEE",
    "RISK_EPOCH_UNCERTAINTY",
    "RISK_ANOMALY",
]


RISK_WEIGHTS = {
    "RISK_CROWDING": 0.30,
    "RISK_ECCENTRICITY": 0.20,
    "RISK_LOW_PERIGEE": 0.15,
    "RISK_EPOCH_UNCERTAINTY": 0.15,
    "RISK_ANOMALY": 0.20,
}


SUMMARY_COLUMNS = [
    "OBJECT_NAME",
    "NORAD_CAT_ID",
    "ORBIT_BAND",
    "ALTITUDE_KM",
    "ECCENTRICITY",
    "PERIGEE_KM",
    "EPOCH_AGE_HOURS",
    "ANOMALY_FLAG",
    "CONJUNCTION_RISK_SCORE",
    "RISK_TIER",
    "RISK_REASONS",
]


def load_latest_anomalies(group_key: str = "active") -> pd.DataFrame:
    pattern = f"data/processed/anomalies_{group_key}_*.csv"
    files = sorted(glob.glob(pattern))

    if not files:
        raise FileNotFoundError(f"No anomaly files found for group '{group_key}'")

    latest = files[-1]
    print(f"[risk] Loading → {latest}")

    return pd.read_csv(latest)


def percentile_score(series: pd.Series, higher_is_riskier: bool = True) -> pd.Series:
    values = pd.to_numeric(series, errors="coerce")

    scores = values.rank(pct=True) * 100

    if not higher_is_riskier:
        scores = 100 - scores

    return scores.fillna(0)


def build_crowding_score(df: pd.DataFrame) -> pd.Series:
    """
    Estimate crowding from the actual dataset.

    More objects in the same orbit band means higher band-level crowding risk.
    """
    band_counts = df["ORBIT_BAND"].value_counts(normalize=True)

    return df["ORBIT_BAND"].map(band_counts).fillna(0) * 100


def assign_risk_tier(score: float) -> str:
    if score >= 80:
        return "CRITICAL"
    if score >= 60:
        return "HIGH"
    if score >= 35:
        return "MEDIUM"
    return "LOW"


def build_risk_reasons(df: pd.DataFrame) -> pd.Series:
    reasons = []

    for _, row in df.iterrows():
        row_reasons = []

        if row["RISK_CROWDING"] >= 75:
            row_reasons.append("crowded_orbit_band")

        if row["RISK_ECCENTRICITY"] >= 90:
            row_reasons.append("high_eccentricity")

        if row["RISK_LOW_PERIGEE"] >= 90:
            row_reasons.append("low_perigee")

        if row["RISK_EPOCH_UNCERTAINTY"] >= 90:
            row_reasons.append("stale_epoch")

        if row["RISK_ANOMALY"] >= 100:
            row_reasons.append("anomaly_flagged")

        if not row_reasons:
            row_reasons.append("baseline_orbital_risk")

        reasons.append(", ".join(row_reasons))

    return pd.Series(reasons, index=df.index)


def compute_conjunction_risk(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    required_columns = [
        "ORBIT_BAND",
        "ECCENTRICITY",
        "PERIGEE_KM",
        "EPOCH_AGE_HOURS",
        "ANOMALY_FLAG",
    ]

    missing = [col for col in required_columns if col not in df.columns]

    if missing:
        raise ValueError(f"Missing required risk columns: {missing}")

    df["RISK_CROWDING"] = build_crowding_score(df)
    df["RISK_ECCENTRICITY"] = percentile_score(df["ECCENTRICITY"], higher_is_riskier=True)
    df["RISK_LOW_PERIGEE"] = percentile_score(df["PERIGEE_KM"], higher_is_riskier=False)
    df["RISK_EPOCH_UNCERTAINTY"] = percentile_score(
        df["EPOCH_AGE_HOURS"],
        higher_is_riskier=True,
    )
    df["RISK_ANOMALY"] = df["ANOMALY_FLAG"].astype(float) * 100

    df["CONJUNCTION_RISK_SCORE"] = 0.0

    for feature, weight in RISK_WEIGHTS.items():
        df["CONJUNCTION_RISK_SCORE"] += weight * df[feature]

    df["CONJUNCTION_RISK_SCORE"] = df["CONJUNCTION_RISK_SCORE"].round(2)
    df["RISK_TIER"] = df["CONJUNCTION_RISK_SCORE"].apply(assign_risk_tier)
    df["RISK_REASONS"] = build_risk_reasons(df)

    return df


def save_results(df: pd.DataFrame, group_key: str = "active") -> str:
    os.makedirs("data/processed", exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    path = f"data/processed/risk_{group_key}_{timestamp}.csv"

    df.to_csv(path, index=False)

    print(f"[risk] Saved → {path}")

    return path


def print_risk_summary(df: pd.DataFrame, n: int = 15) -> None:
    print("\n[risk] Risk tier distribution:")
    print(df["RISK_TIER"].value_counts())

    top = df.nlargest(n, "CONJUNCTION_RISK_SCORE")
    columns = [col for col in SUMMARY_COLUMNS if col in top.columns]

    print(f"\n[risk] Top {n} highest risk objects:")
    print(top[columns].to_string(index=False))


if __name__ == "__main__":
    anomalies_df = load_latest_anomalies("active")
    risk_df = compute_conjunction_risk(anomalies_df)

    print_risk_summary(risk_df)
    save_results(risk_df)