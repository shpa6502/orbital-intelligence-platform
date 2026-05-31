import pandas as pd
import numpy as np
import glob
import os
from datetime import datetime, timezone

# Earth's gravitational constant × Earth's mass (km³/s²)
GM = 398600.4418
# Earth's mean radius (km)
EARTH_RADIUS_KM = 6371.0


def load_latest_clean(group_key: str = "active") -> pd.DataFrame:
    pattern = f"data/processed/clean_{group_key}_*.csv"
    files = sorted(glob.glob(pattern))
    if not files:
        raise FileNotFoundError(f"No cleaned files found for group '{group_key}'")
    latest = files[-1]
    print(f"[features] Loading → {latest}")
    df = pd.read_csv(latest)
    df["EPOCH"] = pd.to_datetime(df["EPOCH"], utc=True, format="mixed")
    return df


def build_features(group_key: str = "active", save: bool = True) -> pd.DataFrame:
    df = load_latest_clean(group_key)
    print(f"[features] Records loaded : {len(df)}")

    # Feature 1: Orbital period (minutes)
    # Mean motion is revolutions per day → period = 1440 / mean_motion
    df["ORBITAL_PERIOD_MIN"] = 1440.0 / df["MEAN_MOTION"]

    # Feature 2: Semi-major axis (km) from Kepler's third law
    # mean_motion in rev/day → convert to rad/s
    n_rad_s = df["MEAN_MOTION"] * 2 * np.pi / 86400.0
    df["SEMI_MAJOR_AXIS_KM"] = (GM / n_rad_s ** 2) ** (1 / 3)

    # Feature 3: Approximate altitude (km)
    # Altitude = semi-major axis - Earth radius (assumes near-circular orbit)
    df["ALTITUDE_KM"] = df["SEMI_MAJOR_AXIS_KM"] - EARTH_RADIUS_KM

    # Feature 4: Orbit band classification
    def classify_orbit(alt):
        if alt < 0:
            return "INVALID"
        elif alt < 2000:
            return "LEO"
        elif alt < 35786:
            return "MEO"
        elif alt < 35900:
            return "GEO"
        else:
            return "HEO"

    df["ORBIT_BAND"] = df["ALTITUDE_KM"].apply(classify_orbit)

    # Feature 5: Epoch age (hours since data was recorded)
    now = pd.Timestamp.now(tz="UTC")
    df["EPOCH_AGE_HOURS"] = (now - df["EPOCH"]).dt.total_seconds() / 3600.0

    # Feature 6: Perigee and apogee altitude (km)
    df["PERIGEE_KM"] = df["SEMI_MAJOR_AXIS_KM"] * (1 - df["ECCENTRICITY"]) - EARTH_RADIUS_KM
    df["APOGEE_KM"] = df["SEMI_MAJOR_AXIS_KM"] * (1 + df["ECCENTRICITY"]) - EARTH_RADIUS_KM

    print(f"[features] Features built : {list(df.columns)}")
    print(f"\n[features] Orbit band distribution:")
    print(df["ORBIT_BAND"].value_counts())

    if save:
        os.makedirs("data/processed", exist_ok=True)
        ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        path = f"data/processed/features_{group_key}_{ts}.csv"
        df.to_csv(path, index=False)
        print(f"\n[features] Saved → {path}")

    return df


if __name__ == "__main__":
    df = build_features("active")
    print(f"\nShape : {df.shape}")
    print(df[["OBJECT_NAME", "ALTITUDE_KM", "ORBITAL_PERIOD_MIN", "ORBIT_BAND", "EPOCH_AGE_HOURS"]].head(5))