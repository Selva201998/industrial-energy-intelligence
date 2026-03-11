import pandas as pd
from dataclasses import dataclass
from typing import Any


@dataclass
class AnalysisResult:
    type: str  # "scalar" | "timeseries"
    value: Any
    unit: str
    summary: str


def load_data(csv_path: str = "data.csv") -> pd.DataFrame:
    df = pd.read_csv(csv_path, parse_dates=["timestamp"])
    
    # Sort just in case the CSV isn't perfectly chronological
    df = df.sort_values("timestamp")
    
    # Use forward fill to replace missing values (up to a limit, e.g. 4 hours / 16 intervals)
    df["value_kw"] = df["value_kw"].ffill(limit=16)
    
    # Drop any remaining unfillable rows (e.g. missing at the very start of the file)
    df = df.dropna(subset=["value_kw"])
    
    return df


# --------------------------------------------------
# Average Consumption
# --------------------------------------------------
def get_average_consumption(df: pd.DataFrame, days: int = 7) -> AnalysisResult:
    """Returns average power consumption over the last N days."""
    
    cutoff = df["timestamp"].max() - pd.Timedelta(days=days)
    recent = df[df["timestamp"] >= cutoff]

    avg = recent["value_kw"].mean()

    return AnalysisResult(
        type="scalar",
        value=round(avg, 1),
        unit="kW",
        summary=f"Average consumption over the last {days} days is {avg:.1f} kW.",
    )


# --------------------------------------------------
# Peak Load Forecast
# --------------------------------------------------
def forecast_peak_load(df: pd.DataFrame, days_history: int = 14) -> AnalysisResult:
    """
    Predicts whether peak load will be exceeded tomorrow
    using an Average Daily Profile.
    """

    # Peak threshold
    threshold = df["value_kw"].quantile(0.90)

    cutoff = df["timestamp"].max() - pd.Timedelta(days=days_history)
    recent = df[df["timestamp"] >= cutoff].copy()

    # Average daily profile
    recent["time_of_day"] = recent["timestamp"].dt.strftime("%H:%M")
    forecast_profile = recent.groupby("time_of_day")["value_kw"].mean()

    breaches = forecast_profile[forecast_profile > threshold]
    will_exceed = len(breaches) > 0

    if will_exceed:

        start_time = breaches.index.min()
        end_time = breaches.index.max()

        summary = (
            f"Yes, peak load is expected to be exceeded tomorrow. "
            f"Based on the last {days_history} days, the load is forecasted "
            f"to exceed the peak threshold of {threshold:.1f} kW "
            f"between {start_time} and {end_time}."
        )

    else:

        max_forecast = forecast_profile.max()

        summary = (
            f"No, peak load is not expected to be exceeded tomorrow. "
            f"The predicted maximum load is {max_forecast:.1f} kW, "
            f"which remains below the peak threshold of {threshold:.1f} kW."
        )

    return AnalysisResult(
        type="scalar",
        value=bool(will_exceed),
        unit="boolean",
        summary=summary,
    )


# --------------------------------------------------
# Typical Base Load
# --------------------------------------------------
def get_typical_base_load(df: pd.DataFrame, days: int = 7) -> AnalysisResult:
    """
    Estimates the typical base load using the 10th percentile
    of electricity consumption over the last N days.
    """

    cutoff = df["timestamp"].max() - pd.Timedelta(days=days)
    recent = df[df["timestamp"] >= cutoff]

    base_load = recent["value_kw"].quantile(0.10)

    return AnalysisResult(
        type="scalar",
        value=round(base_load, 1),
        unit="kW",
        summary=f"The typical base load over the last {days} days is approximately {base_load:.1f} kW.",
    )


# --------------------------------------------------
# Min / Max Consumption
# --------------------------------------------------
def get_min_max_consumption(df: pd.DataFrame, days: int = 7) -> AnalysisResult:
    """Returns the minimum and maximum consumption over the last N days."""

    cutoff = df["timestamp"].max() - pd.Timedelta(days=days)
    recent = df[df["timestamp"] >= cutoff]

    max_val = recent["value_kw"].max()
    min_val = recent["value_kw"].min()

    summary = (
        f"Over the last {days} days, the maximum power consumption was "
        f"{max_val:.1f} kW and the minimum was {min_val:.1f} kW."
    )

    return AnalysisResult(
        type="scalar",
        value={"max_kw": round(max_val, 1), "min_kw": round(min_val, 1)},
        unit="kW",
        summary=summary,
    )


# --------------------------------------------------
# Peak Hour
# --------------------------------------------------
def get_peak_hour(df: pd.DataFrame) -> AnalysisResult:
    """
    Finds the hours when the factory typically consumes the most electricity.
    """

    df = df.copy()
    df["hour"] = df["timestamp"].dt.hour

    hourly_avg = df.groupby("hour")["value_kw"].mean().sort_values(ascending=False)

    peak_hour = int(hourly_avg.idxmax())
    peak_avg = hourly_avg.max()

    top3 = hourly_avg.head(3)

    def format_hour(h):
        period = "AM" if h < 12 else "PM"
        display = h if 1 <= h <= 12 else abs(h - 12)
        display = 12 if display == 0 else display
        return f"{h:02d}:00 ({display} {period})"

    top3_str = ", ".join(
        f"{format_hour(h)} — avg {v:.1f} kW" for h, v in top3.items()
    )

    summary = (
        f"The factory typically consumes the most electricity around "
        f"{format_hour(peak_hour)}, with an average of {peak_avg:.1f} kW. "
        f"The top 3 peak hours are: {top3_str}."
    )

    return AnalysisResult(
        type="scalar",
        value={"peak_hour": peak_hour, "avg_kw": round(peak_avg, 1)},
        unit="kW",
        summary=summary,
    )


# --------------------------------------------------
# Highest Consumption Day
# --------------------------------------------------
def get_highest_consumption_day(df: pd.DataFrame) -> AnalysisResult:
    """
    Identifies the calendar day with the highest peak electricity consumption.
    """

    df = df.copy()
    df["date"] = df["timestamp"].dt.date

    daily_peak = df.groupby("date")["value_kw"].max()
    daily_avg = df.groupby("date")["value_kw"].mean()

    worst_day = daily_peak.idxmax()
    worst_peak = daily_peak.max()
    worst_avg = daily_avg.loc[worst_day]

    peak_timestamp = df.loc[df["value_kw"] == worst_peak, "timestamp"].iloc[0]

    peak_time = peak_timestamp.strftime("%H:%M")

    top3 = daily_peak.sort_values(ascending=False).head(3)

    top3_str = ", ".join(
        f"{pd.to_datetime(d).strftime('%d %b')} ({v:.1f} kW)"
        for d, v in top3.items()
    )

    summary = (
        f"The highest load day was {pd.to_datetime(worst_day).strftime('%A, %d %B %Y')}. "
        f"Peak demand reached {worst_peak:.1f} kW at {peak_time}. "
        f"The daily average load was {worst_avg:.1f} kW. "
        f"Top 3 highest load days: {top3_str}."
    )

    return AnalysisResult(
        type="scalar",
        value={
            "date": str(worst_day),
            "peak_kw": round(worst_peak, 1),
            "daily_avg_kw": round(worst_avg, 1),
            "peak_time": peak_time,
        },
        unit="kW",
        summary=summary,
    )


# --------------------------------------------------
# Load Variability (Advanced Metric)
# --------------------------------------------------
def get_load_variability(df: pd.DataFrame) -> AnalysisResult:
    """
    Measures how stable electricity consumption is over time.
    Uses coefficient of variation (std / mean).
    """

    mean_load = df["value_kw"].mean()
    std_load = df["value_kw"].std()

    variability = std_load / mean_load

    summary = (
        f"The load variability index is {variability:.2f}. "
        f"This indicates how much electricity consumption fluctuates "
        f"relative to the average demand."
    )

    return AnalysisResult(
        type="scalar",
        value=round(variability, 2),
        unit="ratio",
        summary=summary,
    )
