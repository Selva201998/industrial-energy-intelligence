# Industrial Energy Intelligence — Original Project Brief

**Original task time estimate:** ~2 hours
**Tools:** Claude Code, Google, whatever you normally use

---

## Setup

```bash
python -m venv .venv
source .venv/bin/activate       # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python generate_data.py         # creates data.csv
export GROQ_API_KEY=...         # configure your own API key
```

---

## Background

This project is an AI assistant for energy managers at industrial companies. You're getting a lean version of our backend:

- `analytics_library.py` — analysis functions (one already implemented as an example)
- `agent.py` — AI agent with tool calling (Groq is a fast LLM API — the client is fully set up)
- `data.csv` — 15-minute power readings (kW) from an industrial plant, 30 days (generated via `generate_data.py`)

---

## Task

An energy manager asks:

> *"Will I exceed peak load tomorrow?"*

Running `python agent.py` should make the agent answer this question clearly — in a way a non-technical user can understand, with a concrete assessment and reasoning.

**Specifically:**

1. Implement `forecast_peak_load()` in `analytics_library.py`
2. Implement `execute_tool()` in `agent.py`
3. Add one more analysis function of your choice — something you think would be genuinely useful for an energy manager. Register it as a tool so the agent can use it. It doesn't need to be sophisticated — a simple, useful metric is enough.

The peak load threshold is the 90th percentile of the historical data. The forecasting method is your choice — briefly justify it in the README.

---

## Submission

- Your modified files (GitHub link or ZIP)
- README covering:
  - Which forecasting method did you choose and why?
  - How would you extend and deploy this robustly in production? (e.g. scheduling, monitoring, data reliability)
  - How would you make the agent more robust against hallucination — cases where the LLM states something confidently that isn't backed by the data?
  - What would you improve with more time?

Keep it concise — we're interested in your thinking, not a full design doc.
