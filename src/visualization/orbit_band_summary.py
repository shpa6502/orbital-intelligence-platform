import glob
import os

import matplotlib.pyplot as plt
import pandas as pd


FIGURE_DIR = "reports/figures"


def load_latest_features(group_key: str = "active") -> pd.DataFrame:
    pattern = f"data/processed/features_{group_key}_*.csv"
    files = sorted(glob.glob(pattern))

    if not files:
        raise FileNotFoundError(f"No feature files found for group '{group_key}'")

    latest = files[-1]
    print(f"[viz] Loading → {latest}")

    return pd.read_csv(latest)


def plot_orbit_band_distribution(df: pd.DataFrame, save: bool = True) -> None:
    counts = df["ORBIT_BAND"].value_counts()

    print(f"\n[viz] Orbit band counts:\n{counts}")

    fig, ax = plt.subplots(figsize=(8, 5))
    counts.plot(kind="bar", ax=ax)

    ax.set_title("Satellite Count by Orbit Band")
    ax.set_xlabel("Orbit Band")
    ax.set_ylabel("Number of Satellites")
    ax.tick_params(axis="x", rotation=0)

    for i, value in enumerate(counts):
        ax.text(i, value + 50, str(value), ha="center")

    plt.tight_layout()

    if save:
        os.makedirs(FIGURE_DIR, exist_ok=True)
        path = f"{FIGURE_DIR}/orbit_band_distribution.png"
        plt.savefig(path, dpi=150)
        print(f"[viz] Saved → {path}")

    plt.close(fig)


def plot_leo_altitude_histogram(df: pd.DataFrame, save: bool = True) -> None:
    leo_altitudes = df[df["ORBIT_BAND"] == "LEO"]["ALTITUDE_KM"]

    fig, ax = plt.subplots(figsize=(10, 5))
    ax.hist(leo_altitudes, bins=80)

    ax.set_title("Altitude Distribution of LEO Satellites")
    ax.set_xlabel("Altitude (km)")
    ax.set_ylabel("Number of Satellites")

    plt.tight_layout()

    if save:
        os.makedirs(FIGURE_DIR, exist_ok=True)
        path = f"{FIGURE_DIR}/leo_altitude_histogram.png"
        plt.savefig(path, dpi=150)
        print(f"[viz] Saved → {path}")

    plt.close(fig)


if __name__ == "__main__":
    df = load_latest_features("active")
    plot_orbit_band_distribution(df)
    plot_leo_altitude_histogram(df)