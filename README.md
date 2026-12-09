# Industrial Energy Intelligence — AI Analytics & Peak Load Forecasting

## Overview

![Industrial Energy Intelligence Dashboard](assets/ui_screenshot.png)

This project implements an **AI-powered assistant for energy managers** that analyzes industrial electricity consumption data and answers operational questions using analytical tools.

The assistant combines:

- Time-series analytics
- LLM tool calling
- Explainable forecasting

The system enables energy managers to ask questions such as:

- *Will peak load be exceeded tomorrow?*
- *When does the factory typically consume the most electricity?*
- *Which day had the highest load?*
- *What is the typical base load?*

All answers are grounded in **structured analytics functions operating on historical data**.

---

# 1. Forecasting Method Chosen

Implemented a **Simple Average Daily Profile** forecasting approach.

The model groups historical power readings by **time of day** and calculates the average consumption for each 15-minute interval.

This profile is then used to estimate tomorrow’s expected load pattern.

### Why this method?

**Context appropriate**

The dataset contains **30 days of data at 15-minute intervals (2880 observations)**.  
More complex models such as LSTMs or ARIMA would be unnecessary and may reduce interpretability.

**Industrial load patterns are cyclical**

Factory electricity demand typically follows consistent daily patterns based on:

- shift schedules
- machine operation cycles
- working hours

Therefore, a **time-of-day average profile** is often a very strong baseline predictor.

**Explainability**

The model produces explanations such as:

> “Based on the average daily consumption over the last 14 days…”

This makes the forecast **transparent and trustworthy for operational decision-making**.

### Omission of Complex Feature Engineering

Extensive feature engineering (such as rolling windows, lag features, or one-hot encoded temporal features) was intentionally omitted for three reasons:

1. **Dataset Scale:** The dataset is extremely small (30 days of 15-minute intervals). Engineering complex lag features would rapidly consume degrees of freedom and require truncating a significant percentage of the training data.
2. **Cyclical Predictability:** Industrial load is heavily deterministic based on human schedules and machine cycles. Simply grouping by time-of-day naturally captures the most important signal without mathematical overhead.
3. **LLM Explainability:** The system acts as a reasoning tool for an AI agent. An agent can easily and confidently explain an average daily profile to an energy manager. Explaining a prediction derived from a Random Forest trained on 15 lag features would be opaque and reduce user trust.

### Peak Load Definition

Peak load is defined as the **90th percentile of historical demand**.

For the provided dataset:

> Peak threshold ≈ 184.9 kW

If the predicted load exceeds this threshold, the system flags a **potential peak load event**.

### Limitations

This forecasting approach assumes **stable operational schedules**.  
If the factory significantly changes production patterns, adds equipment, or shuts down shifts, the forecast accuracy may decrease.

**Future Mitigation (Concept Drift Detection)**

To handle such schedule shifts autonomously, the system could calculate the average load of the most recent 24 hours against the previous 13 days. If the difference exceeds a certain threshold (e.g., a 20% drop in base load), the system would append a disclaimer warning the user of recent anomalous load behavior.

---

# 2. Production Extension & Robustness

If this system were deployed in production, the following improvements would be implemented.

### Workflow Orchestration

Data ingestion and forecasting tasks should run on a scheduler such as:

- Apache Airflow
- Prefect
- CronJobs

This ensures forecasts are generated automatically (e.g., daily).

---

### Database Layer

Instead of storing data in CSV files, power readings should be stored in a **time-series optimized database** such as:

- TimescaleDB
- InfluxDB

Benefits include:

- efficient time-range queries
- automatic partitioning
- better scalability

---

### Data Validation & Monitoring

Before feeding data into the analytics pipeline, validation should ensure data integrity.

Example validation checks:

- `value_kw >= 0`
- `value_kw <= plant_capacity`
- no missing timestamps
- consistent 15-minute intervals

Tools such as **Great Expectations** can enforce these constraints.

Additionally, monitoring and alerting systems (e.g., **Prometheus + Grafana**) should detect:

- missing data pipelines
- abnormal spikes
- delayed data ingestion.

### Handling Missing Data

In real-world industrial settings, sensors frequently drop offline or networks experience latency. To ensure forecast reliability, the data loading layer explicitly handles missing values:

- **Chronological Sorting**: Ensures data sequence is correct before filling gaps.
- **Forward-Fill (Interpolation)**: Missing values are carried forward from the last known reading (up to a limit of 4 hours).
- **Graceful Dropping**: If a gap exceeds the safe interpolation limit, remaining unfillable rows are dropped to prevent hallucinated averages.

---

# 3. Mitigating LLM Hallucinations

LLMs can generate incorrect answers if not properly constrained.  
To mitigate this, the agent is designed with **tool-grounded reasoning**.

### Constrained System Prompt

The system prompt instructs the model to rely on tool outputs:

> “Answer only based on the data returned by the analytical tools.”

If the tools do not provide sufficient data, the assistant should respond:

> “I do not have enough data to answer that.”

---

### Structured Tool Outputs

All analytical tools return structured outputs using:

```python
dataclasses.asdict()
```

This ensures the LLM receives deterministic JSON data, reducing ambiguity.

### Low Temperature

The LLM is configured with low temperature (≈0–0.1) to prioritize deterministic responses rather than creative generation.

### Audit Logging

For production deployment, both:

- tool execution outputs
- LLM responses

should be logged. This allows administrators to trace and debug decisions made by the system.

---

# 4. Additional Analytics Features

Several analytical tools were implemented to support operational questions:

| Tool | Purpose |
|------|---------|
| `get_average_consumption` | Calculates average load over recent days |
| `forecast_peak_load` | Predicts if tomorrow’s load exceeds the peak threshold |
| `get_typical_base_load` | Estimates baseline power consumption |
| `get_min_max_consumption` | Returns recent min and max demand |
| `get_peak_hour` | Identifies typical daily peak hours |
| `get_highest_consumption_day` | Finds the day with the highest recorded load |
| `get_load_variability` | Measures consumption stability |

These tools allow the assistant to answer a wide range of operational questions.

### Dashboards View

The application also includes a frontend dashboard to visualize historical consumption data trends (7D, 14D, 1M, All) pulled directly from the time-series database.

![Power Consumption Dashboard](assets/power_consumption.png)

---

# 5. New Feature Added: Typical Base Load

I added a new analysis metric:

`get_typical_base_load`

This calculates the 10th percentile of recent electricity consumption.

This is a common metric used in energy management to estimate baseline consumption — the power required to operate essential systems when production is minimal.

Understanding base load helps identify:

- idle equipment
- overnight energy drain
- inefficiencies in facility operations.

---

# 6. Future Improvements

If more time were available, the following enhancements could improve the system.

### Data-Driven Feature Selection (Why No Weekday/Weekend Split in Future Improvements)

In many industrial settings, engineering a "Weekday vs. Weekend" feature improves forecasting models because factories shut down on Sundays. 

However, exploratory data analysis of this specific dataset revealed that the physical plant operates a massive, consistent baseload 24/7. Consumption on Saturday and Sunday (e.g., ~43,714 kW and ~42,996 kW, respectively) is on par with, or even exceeds, peak midweek consumption (e.g., Wednesday at ~42,988 kW). 

![Load Profile Chart by Day of Week](assets/load_profile_chart.png)

Because the load profile is agnostic to the day of the week, adding a `is_weekend` split into the forecasting methodology would artificially bifurcate the data and weaken the model rather than improve it.

### Improved Error Handling

Tool execution could include more robust error handling so the LLM can recover from failures rather than terminating the process.

### Conversational Context

Adding conversational memory would allow follow-up questions such as:

> “What about next week?”

This could be implemented using:

- LangChain memory modules
- conversation state storage.

---

# 7. Setup Instructions

### 1. Create Virtual Environment

```bash
python -m venv .venv
```

Activate the environment:

```bash
source .venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Generate Sample Dataset

```bash
python generate_data.py
```

This will create the synthetic energy consumption dataset.

### 4. Set API Key

Create an environment variable:

```bash
export GROQ_API_KEY="your_api_key"
```

Alternatively create a `.env` file:

```env
GROQ_API_KEY=your_api_key
```

### 5. Run the Agent

```bash
python agent.py
```

Example question:

> Will peak load be exceeded tomorrow?

---

## Conclusion

This solution prioritizes:

- interpretability
- operational reliability
- explainable analytics

rather than complex machine learning models.

For industrial energy management systems, clear explanations and trustworthy predictions are often more valuable than highly complex models.
