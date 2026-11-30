import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path
import os
from dotenv import load_dotenv
from sqlalchemy import select, create_engine, text

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def date_range(days):
    now = datetime.now(timezone.utc)
    days_ago = now - timedelta(days=days)
    return now, days_ago

def load_observations(days=7, database_url=None):
    if database_url is None:
        load_dotenv()
        database_url = os.environ["DATABASE_URL"]

    engine = create_engine(database_url)

    now, days_ago = date_range(days=days)
    stmt = text("""
        SELECT *
        FROM station_observations
        WHERE station_timestamp BETWEEN :start AND :end
    """)
    logger.info("Select last %s days executed", days)
    return pd.read_sql(stmt, engine, params={"start": days_ago, "end": now})

def fit_harmonic_regression(group, columns, target):
    values = group[columns].to_numpy(dtype=float)
    y = group[target].to_numpy(dtype=float)
    if len(y) <= len(columns) + 1 or y.max() == y.min():
        return np.nan, None

    design = np.column_stack([np.ones(len(y)), values])
    coefficients, _, _, _ = np.linalg.lstsq(design, y, rcond=None)
    predictions = design @ coefficients
    residuals = y - predictions
    ss_res = np.sum(residuals ** 2)
    ss_tot = np.sum((y - y.mean()) ** 2)
    r_squared = float(1 - ss_res / ss_tot)
    return r_squared, predictions

def plot_station_fit(group, target, label, output_path, r_squared, predictions):
    hours = group["hour_of_day"].to_numpy()
    observed = group[target].to_numpy()
    order = np.argsort(hours)

    plt.figure(figsize=(10, 5))
    plt.scatter(hours, observed, s=8, alpha=0.3, label="observed")
    plt.plot(hours[order], predictions[order], color="red", linewidth=2, label="fitted")
    plt.xlabel("Hour of day (Europe/Madrid)")
    plt.ylabel(target)
    plt.title(f"{label} R^2 station {group.name}: {r_squared:.3f}")
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_path)
    plt.close()

def summarize(df):
    print("Shape:", df.shape)

    local_time = df["observed_at"].dt.tz_convert("Europe/Madrid")
    hour_of_day = (
        local_time.dt.hour
        + local_time.dt.minute / 60
        + local_time.dt.second / 3600
    )
    df["hour_of_day"] = hour_of_day
    df["local_date"] = local_time.dt.date
    for target in ["free_bikes", "empty_slots"]:
        station_day_mean = df.groupby(["station_id", "local_date"])[
            target
        ].transform("mean")
        df[f"{target}_centered"] = df[target] - station_day_mean
    for harmonic in range(1, 5):
        angle = 2 * np.pi * harmonic * hour_of_day / 24
        df[f"hour_sin_{harmonic}"] = np.sin(angle)
        df[f"hour_cos_{harmonic}"] = np.cos(angle)

    quality = pd.DataFrame({
        "dtype": df.dtypes.astype(str),
        "nulls": df.isna().sum(),
    })
    print("\nNulls per column:")
    print(quality)

    numeric_columns = ["latitude", "longitude", "free_bikes", "empty_slots"]
    non_numeric = {}
    for column in numeric_columns:
        coerced = pd.to_numeric(df[column], errors="coerce")
        non_numeric[column] = int((df[column].notna() & coerced.isna()).sum())

    print("\nNon-numeric values in numeric columns:")
    print(pd.Series(non_numeric, name="non_numeric"))

    missing_ts_stations = df.loc[df["station_timestamp"].isna(), "station_id"].unique()
    print("\nStations with a null station_timestamp:", len(missing_ts_stations))

    observation_times = pd.DatetimeIndex(
        df["observed_at"].drop_duplicates().sort_values()
    )
    intervals = observation_times.to_series().diff().dropna().dt.total_seconds() / 60
    print(observation_times, intervals)

    print("\nMinutes between collection runs:")
    print(intervals.describe())
    print("Intervals over 15 minutes:", int((intervals > 15).sum()))

    print("\nInterval counts rounded to whole minutes:")
    print(intervals.round().value_counts().sort_index().head(20))

    plt.hist(intervals, bins=50)
    plt.xlabel("Minutes between collection runs")
    plt.ylabel("Count")
    plt.title("Collection interval distribution")
    plt.tight_layout()
    output_path = Path("data/interval_distribution.png")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(output_path)
    plt.close()
    print("Saved interval distribution to:", output_path)

    harmonic_columns = [
        f"hour_{wave}_{harmonic}"
        for harmonic in range(1, 5)
        for wave in ("sin", "cos")
    ]
    correlation_columns = harmonic_columns + ["free_bikes", "empty_slots"]
    station_matrices = df.groupby("station_id")[correlation_columns].corr()
    average_matrix = station_matrices.groupby(level=1, sort=False).mean()

    print("\nAverage within-station correlation matrix:")
    print(average_matrix)

    station_groups = list(df.groupby("station_id"))
    station_lookup = dict(station_groups)
    r_squared_targets = [
        "free_bikes",
        "empty_slots",
        "free_bikes_centered",
        "empty_slots_centered",
    ]
    r_squared = pd.DataFrame(
        {
            target: [
                fit_harmonic_regression(group, harmonic_columns, target)[0]
                for _, group in station_groups
            ]
            for target in r_squared_targets
        },
        index=[station_id for station_id, _ in station_groups],
    )
    print("\nAverage per-station R^2 from hour harmonics:")
    print(r_squared.mean())

    plot_target = "free_bikes"
    station_scores = r_squared[plot_target].dropna()
    highest_station = station_scores.idxmax()
    median_station = (station_scores - station_scores.median()).abs().idxmin()
    data_dir = Path("data")
    data_dir.mkdir(parents=True, exist_ok=True)
    for label, station_id in [("highest", highest_station), ("median", median_station)]:
        group = station_lookup[station_id]
        r2, predictions = fit_harmonic_regression(group, harmonic_columns, plot_target)
        output_path = data_dir / f"{label}_r2_station_fit.png"
        plot_station_fit(
            group,
            plot_target,
            label,
            output_path,
            r2,
            predictions,
        )
        print(f"Saved {label} R^2 station fit:", output_path)

def main():
    summarize(load_observations(days=7))

if __name__ == "__main__":
    main()
