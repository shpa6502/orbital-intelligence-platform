import glob
import os
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import RobustScaler


FEATURES = [
    "MEAN_MOTION",
    "ECCENTRICITY",
    "INCLINATION",
    "BSTAR",
    "ORBITAL_PERIOD_MIN",
    "ALTITUDE_KM",
    "PERIGEE_KM",
    "APOGEE_KM",
    "EPOCH_AGE_HOURS",
]

OUTPUT_COLUMNS = [
    "OBJECT_NAME",
    "NORAD_CAT_ID",
    "ORBIT_BAND",
    "ALTITUDE_KM",
    "ECCENTRICITY",
    "BSTAR",
    "EPOCH_AGE_HOURS",
    "ANOMALY_SCORE",
    "ANOMALY_PERCENTILE",
    "ANOMALY_SEVERITY",
    "ANOMALY_REASONS",
]


def load_latest_features(group_key: str = "active") -> pd.DataFrame:
    pattern = f"data/processed/features_{group_key}_*.csv"
    files = sorted(glob.glob(pattern))

    if not files:
        raise FileNotFoundError(f"No feature files found for group '{group_key}'")

    latest = files[-1]
    print(f"[model] Loading → {latest}")

    return pd.read_csv(latest)


def prepare_feature_matrix(df: pd.DataFrame) -> tuple[pd.DataFrame, list[str]]:
    available_features = [feature for feature in FEATURES if feature in df.columns]

    if len(available_features) != len(FEATURES):
        missing = sorted(set(FEATURES) - set(available_features))
        raise ValueError(f"Missing required model features: {missing}")

    X = df[available_features].copy()

    for col in available_features:
        X[col] = pd.to_numeric(X[col], errors="coerce")

    before = len(X)
    valid_index = X.dropna().index
    dropped = before - len(valid_index)

    if dropped > 0:
        print(f"[model] Dropped rows with missing model features: {dropped}")

    return X.loc[valid_index], available_features


def add_reason_codes(df: pd.DataFrame) -> pd.Series:
    reasons = []

    for _, row in df.iterrows():
        row_reasons = []

        if row["ECCENTRICITY"] >= df["ECCENTRICITY"].quantile(0.99):
            row_reasons.append("high_eccentricity")

        if row["BSTAR"] >= df["BSTAR"].quantile(0.99):
            row_reasons.append("high_drag_bstar")

        if row["ALTITUDE_KM"] >= df["ALTITUDE_KM"].quantile(0.99):
            row_reasons.append("very_high_altitude")

        if row["PERIGEE_KM"] <= df["PERIGEE_KM"].quantile(0.01):
            row_reasons.append("low_perigee")

        if row["EPOCH_AGE_HOURS"] >= df["EPOCH_AGE_HOURS"].quantile(0.99):
            row_reasons.append("stale_epoch")

        if not row_reasons:
            row_reasons.append("multivariate_outlier")

        reasons.append(", ".join(row_reasons))

    return pd.Series(reasons, index=df.index)


def assign_severity(percentile: float) -> str:
    if percentile <= 1:
        return "high"
    if percentile <= 5:
        return "medium"
    return "low"


def run_anomaly_detection(
    df: pd.DataFrame,
    contamination: float = 0.02,
    random_state: int = 42,
) -> pd.DataFrame:
    X, feature_names = prepare_feature_matrix(df)

    model_df = df.loc[X.index].copy()

    scaler = RobustScaler()
    X_scaled = scaler.fit_transform(X)

    model = IsolationForest(
        n_estimators=300,
        contamination=contamination,
        random_state=random_state,
    )

    model.fit(X_scaled)

    scores = model.decision_function(X_scaled)
    flags = model.predict(X_scaled)

    model_df["ANOMALY_SCORE"] = scores
    model_df["ANOMALY_FLAG"] = (flags == -1).astype(int)

    model_df["ANOMALY_PERCENTILE"] = (
        model_df["ANOMALY_SCORE"].rank(pct=True) * 100
    )

    model_df["ANOMALY_SEVERITY"] = model_df["ANOMALY_PERCENTILE"].apply(assign_severity)
    model_df["ANOMALY_REASONS"] = add_reason_codes(model_df)

    anomaly_count = int(model_df["ANOMALY_FLAG"].sum())

    print(f"[model] Features used: {feature_names}")
    print(f"[model] Records scored: {len(model_df)}")
    print(
        f"[model] Anomalies detected: {anomaly_count} / {len(model_df)} "
        f"({anomaly_count / len(model_df) * 100:.2f}%)"
    )

    return model_df


def save_results(df: pd.DataFrame, group_key: str = "active") -> str:
    os.makedirs("data/processed", exist_ok=True)

    timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    path = f"data/processed/anomalies_{group_key}_{timestamp}.csv"

    df.to_csv(path, index=False)

    print(f"[model] Saved → {path}")

    return path


def print_top_anomalies(df: pd.DataFrame, n: int = 15) -> None:
    top = df.nsmallest(n, "ANOMALY_SCORE")

    columns = [col for col in OUTPUT_COLUMNS if col in top.columns]

    print(f"\n[model] Top {n} most anomalous satellites:")
    print(top[columns].to_string(index=False))


if __name__ == "__main__":
    features_df = load_latest_features("active")
    results_df = run_anomaly_detection(features_df)
    print_top_anomalies(results_df)
    save_results(results_df)