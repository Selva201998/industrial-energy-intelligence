import pandas as pd
import numpy as np

np.random.seed(42)

dates = pd.date_range(start="2024-01-01", end="2024-01-30 23:45", freq="15min")


def base_load(hour: int, is_weekend: bool) -> float:
    if is_weekend:
        if hour < 6:
            return 30
        elif hour < 9:
            return 70
        elif hour < 18:
            return 110
        else:
            return 60
    else:
        if hour < 6:
            return 40
        elif hour < 7:
            return 100
        elif hour < 18:
            return 180
        elif hour < 22:
            return 90
        else:
            return 45


values = []
for dt in dates:
    is_weekend = dt.weekday() >= 5
    base = base_load(dt.hour, is_weekend)
    noise = np.random.normal(0, 8)
    values.append(max(10, base + noise))

values = np.array(values)

# 6 clear peak events well above the 90th percentile threshold
peak_slots = [300, 301, 302, 720, 721, 1100, 1101, 1102, 1500, 2000, 2001, 2500, 2501, 2502]
for idx in peak_slots:
    if idx < len(values):
        values[idx] = np.random.uniform(270, 320)

df = pd.DataFrame({"timestamp": dates, "value_kw": np.round(values, 1)})
df.to_csv("data.csv", index=False)

threshold = df["value_kw"].quantile(0.9)
print(f"Generated {len(df)} rows (15-min intervals) → data.csv")
print(f"Peak threshold (90th percentile): {threshold:.1f} kW")
print(f"Max value: {df['value_kw'].max():.1f} kW")
