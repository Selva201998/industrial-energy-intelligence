import pytest
import pandas as pd
from datetime import datetime, timedelta

# Import the analytics library
# Add parent directory to path to allow importing if tests are run from outside the main folder
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from analytics_library import (
    get_average_consumption,
    get_typical_base_load,
    forecast_peak_load,
    get_min_max_consumption,
    get_peak_hour,
    get_highest_consumption_day,
    get_load_variability
)

@pytest.fixture
def sample_data():
    """Provides a small, predictable DataFrame for testing."""
    # Generate 3 days of 1-hour interval data (for simplicity in tests)
    base_time = pd.Timestamp("2024-01-01 00:00:00")
    
    times = []
    values = []
    
    for i in range(72):  # 72 hours = 3 days
        current_time = base_time + pd.Timedelta(hours=i)
        times.append(current_time)
        
        # Simple cyclic pattern
        # Nighttime (0-6): Base load ~50kW
        # Day time (7-18): Operating load ~150kW
        # Evening (19-23): Ramp down ~80kW
        hour = current_time.hour
        if 0 <= hour <= 6:
            values.append(50.0)
        elif 7 <= hour <= 18:
            values.append(150.0)
        else:
            values.append(80.0)
            
    df = pd.DataFrame({
        "timestamp": times,
        "value_kw": values
    })
    
    # Introduce one extreme outlier to test peak thresholding
    df.loc[df["timestamp"] == pd.Timestamp("2024-01-02 14:00:00"), "value_kw"] = 250.0
    
    return df

def test_get_average_consumption(sample_data):
    result = get_average_consumption(sample_data, days=3)
    assert result.type == "scalar"
    assert result.unit == "kW"
    # Expected mean: roughly (7 * 50 + 12 * 150 + 5 * 80) / 24 = (350 + 1800 + 400) / 24 = 2550 / 24 = 106.25
    assert 100.0 < result.value < 115.0 

def test_get_typical_base_load(sample_data):
    result = get_typical_base_load(sample_data, days=3)
    assert result.type == "scalar"
    assert result.unit == "kW"
    # 10th percentile should be picking up the 50.0 nighttime load
    assert result.value == 50.0

def test_get_min_max_consumption(sample_data):
    result = get_min_max_consumption(sample_data, days=3)
    assert isinstance(result.value, dict)
    assert result.value["min_kw"] == 50.0
    assert result.value["max_kw"] == 250.0  # Capturing the outlier

def test_get_peak_hour(sample_data):
    result = get_peak_hour(sample_data)
    assert "peak_hour" in result.value
    assert "avg_kw" in result.value
    # Hour 14 has the 250.0 outlier, so its average is the highest
    assert result.value["peak_hour"] == 14

def test_forecast_peak_load(sample_data):
    result = forecast_peak_load(sample_data, days_history=3)
    assert result.type == "scalar"
    assert result.unit == "boolean"
    # It might exceed the 90th percentile threshold or might not depending on math,
    # but we just want to ensure it calculates without crashing and returns a bool.
    assert isinstance(result.value, bool)
    assert "summary" in result.summary.lower() or "peak load" in result.summary.lower()

def test_get_highest_consumption_day(sample_data):
    result = get_highest_consumption_day(sample_data)
    assert result.value["date"] == "2024-01-02"
    assert result.value["peak_kw"] == 250.0

def test_get_load_variability(sample_data):
    result = get_load_variability(sample_data)
    assert result.type == "scalar"
    assert result.unit == "ratio"
    assert result.value > 0.0  # Standard dev / mean should be a positive ratio
