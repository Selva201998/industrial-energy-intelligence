import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uvicorn

# Import our existing logic
# Using a try/except in case someone runs it directly without setting up their venv properly
try:
    from agent import run_agent
except ImportError:
    pass

app = FastAPI(title="Jouly AI Energy Assistant API")

# Allow CORS so our frontend can communicate with this API
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, restrict this to the frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    response: str

@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    try:
        # Run our existing LLM agent logic
        # It expects GROQ_API_KEY environment variable to be set
        answer = run_agent(request.message)
        return ChatResponse(response=answer)
    except Exception as e:
        return ChatResponse(response=f"Error executing agent: {str(e)}")

@app.get("/health")
def health_check():
    return {"status": "ok"}

@app.get("/api/data")
def get_historical_data(days: int = 14):
    """
    Returns time-series data for the frontend Chart.js visualization.
    Downsamples the data slightly so we don't crash the browser.
    """
    import pandas as pd
    import json
    
    try:
        # We read the data directly here for the API, separating it from the agent's logic
        df = pd.read_csv("data.csv", parse_dates=["timestamp"])
        
        # Filter for the requested number of days
        cutoff = df["timestamp"].max() - pd.Timedelta(days=days)
        filtered = df[df["timestamp"] >= cutoff].copy()
        
        # If there are too many data points, take a representative selection to avoid DOM lag
        max_points = 500
        if len(filtered) > max_points:
            filtered = filtered.sample(n=max_points).sort_values("timestamp")
            
        # Format for Chart.js
        labels = filtered["timestamp"].dt.strftime("%Y-%m-%d %H:%M").tolist()
        values = filtered["value_kw"].tolist()
        
        return {"labels": labels, "values": values}
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    print("Starting Jouly FastAPI Server on port 8000...")
    uvicorn.run(app, host="0.0.0.0", port=8000)
