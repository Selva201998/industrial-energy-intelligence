import json
import os
from dotenv import load_dotenv

load_dotenv()

from groq import Groq
import analytics_library as lib

client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
df = lib.load_data("data.csv")

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_average_consumption",
            "description": "Returns the average power consumption over the last N days.",
            "parameters": {
                "type": "object",
                "properties": {
                    "days": {
                        "type": "integer",
                        "description": "Number of days to average over. MUST be an integer number, e.g. 7 (no quotes). Default: 7.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "forecast_peak_load",
            "description": (
                "Forecasts whether peak load (90th percentile of historical data) "
                "will be exceeded tomorrow. Returns expected peak time window and reasoning."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "days_history": {
                        "type": "integer",
                        "description": "Days of history to use. MUST be an integer number, e.g. 14 (no quotes). Default: 14.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_typical_base_load",
            "description": "Calculates the typical base load (idle power drain) over the last N days.",
            "parameters": {
                "type": "object",
                "properties": {
                    "days": {
                        "type": "integer",
                        "description": "Number of days of history to use. MUST be an integer number, e.g. 7 (no quotes). Default: 7.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_min_max_consumption",
            "description": "Returns the maximum and minimum power consumption over the last N days.",
            "parameters": {
                "type": "object",
                "properties": {
                    "days": {
                        "type": "integer",
                        "description": "Number of days of history to use. MUST be an integer number, e.g. 7 (no quotes). Default: 7.",
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_peak_hour",
            "description": (
                "Identifies the hours of the day when the factory typically consumes the most electricity. "
                "Returns the top 3 peak hours ranked by average kW, based on all historical data. "
                "Use this when the user asks: 'When does the factory use the most power?' or 'What is the daily peak time?'"
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_highest_consumption_day",
            "description": (
                "Identifies which calendar day had the highest peak electricity consumption. "
                "Returns the date, the peak kW value, the daily average, and the top 3 highest load days. "
                "Use this when the user asks: 'Which day had the highest load?', 'What was our worst energy day?', "
                "or 'When did we consume the most power?'"
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_load_variability",
            "description": (
                "CALL THIS FUNCTION to measure how stable or volatile the factory's electricity consumption is. "
                "Returns the variability index (coefficient of variation = std / mean). "
                "You MUST call this function and report its result when the user asks: "
                "'How stable is our electricity usage?', 'Are there fluctuations?', or 'How consistent is the load?'"
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": [],
            },
        },
    },
]



def execute_tool(name: str, args: dict) -> dict:
    import dataclasses
    
    # Remove dummy arguments if present
    args.pop("_dummy", None)

    # Dynamically find the function
    func = getattr(lib, name, None)
    if not func:
        raise ValueError(f"Tool {name} not found in analytics_library.")

    # Call function with dataframe + remaining arguments
    result = func(df, **args)

    return dataclasses.asdict(result)


def run_agent(question: str) -> str:
    messages = [
        {
            "role": "system",
            "content": (
                "You are an AI assistant for energy managers at industrial companies. "
                "Always answer in English, precisely and in a way that non-technical users can understand. "
                "IMPORTANT: You have access to real-time data tools. When answering any question about energy data, "
                "you MUST call the appropriate tool and use its result. "
                "Do NOT describe what a function does — CALL IT and report the actual result. "
                "When using tools that take integer parameters like 'days', always pass a plain number without quotes, e.g. 7 not '7'. "
                "CRITICAL: If a tool call fails, respond with 'I was unable to retrieve that data.' — "
                "do NOT make up or guess any numbers, dates, or values."
            ),
        },
        {"role": "user", "content": question},
    ]

    tool_choice = "auto"
    for _ in range(5):
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=messages,
            tools=TOOLS,
            tool_choice=tool_choice,
            temperature=0,
        )
        choice = response.choices[0]

        if choice.finish_reason == "stop":
            return choice.message.content

        if choice.finish_reason == "tool_calls":
            messages.append(choice.message)
            for tool_call in choice.message.tool_calls:
                name = tool_call.function.name
                
                try:
                    args = json.loads(tool_call.function.arguments or "{}")
                    if args is None:
                        args = {}
                    
                    # Force string arguments to integers where required
                    for k, v in args.items():
                        if k in ["days", "days_history"] and isinstance(v, str):
                            args[k] = int(v)
                            
                    result = execute_tool(name, args)
                    messages.append(
                        {
                            "role": "tool",
                            "content": json.dumps(result),
                            "tool_call_id": tool_call.id,
                        }
                    )
                except Exception as e:
                    messages.append(
                        {
                            "role": "tool",
                            "content": json.dumps({"error": f"Tool execution failed: {str(e)}"}),
                            "tool_call_id": tool_call.id,
                        }
                    )
            # After tools have been executed, force the next call to summarize
            tool_choice = "none"
        else:
            if choice.message.content:
                return choice.message.content
            break

    return "I was unable to complete the analysis. Please try again."


if __name__ == "__main__":
    question = "Will I exceed peak load tomorrow?"
    print(f"Question: {question}\n")
    answer = run_agent(question)
    print(f"Answer:\n{answer}")
