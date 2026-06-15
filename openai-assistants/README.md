# DPX — OpenAI Assistants API Integration

Add DPX tools to any OpenAI Assistant using function calling.

## Setup

### 1. Create the assistant with DPX tools

```python
import openai

client = openai.OpenAI(api_key="YOUR_OPENAI_KEY")

assistant = client.beta.assistants.create(
    name="DPX Treasury Assistant",
    instructions="""You are a DPX treasury intelligence assistant.

For any settlement or pricing request:
1. Call check_oracle_stability first — if UNSTABLE, advise the user to wait
2. If a counterparty wallet is known, call get_esg_score
3. Call get_settlement_quote with amount, FX flag, and ESG score
4. Present: oracle status, ESG standing, fee breakdown, net recipient amount

Do not provide investment advice. Stick to factual DPX protocol data.""",
    model="gpt-4o",
    tools=[
        {
            "type": "function",
            "function": {
                "name": "check_oracle_stability",
                "description": "Check current DPX oracle stability. Returns STABLE, CAUTION, or UNSTABLE with score and reasoning. Call before any settlement.",
                "parameters": { "type": "object", "properties": {}, "required": [] }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_settlement_quote",
                "description": "Get a binding DPX fee quote. Returns core fee, FX fee, ESG fee, all-in rate, and net amount. Valid 300 seconds.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "amountUsd": { "type": "number", "description": "Settlement amount in USD" },
                        "hasFx": { "type": "boolean", "description": "true for cross-currency settlement" },
                        "esgScore": { "type": "number", "description": "Counterparty ESG score 0-100" }
                    },
                    "required": ["amountUsd"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "get_esg_score",
                "description": "Get live ESG score for a counterparty wallet address. Score 0-100.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "address": { "type": "string", "description": "Ethereum wallet address (0x...)" }
                    },
                    "required": ["address"]
                }
            }
        },
        {
            "type": "function",
            "function": {
                "name": "check_rail_health",
                "description": "Check health of a payment rail (SEPA, FedACH, PIX, SWIFT, CHAPS).",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "corridor": { "type": "string", "description": "Rail name" }
                    },
                    "required": []
                }
            }
        }
    ]
)

print(f"Assistant created: {assistant.id}")
```

### 2. Handle tool calls

```python
import requests, json

DPX_BASE = "https://api.untitledfinancial.com"
STABILITY_BASE = "https://stability.untitledfinancial.com"
ESG_BASE = "https://esg.untitledfinancial.com"

def call_dpx_tool(tool_name: str, args: dict) -> dict:
    if tool_name == "check_oracle_stability":
        r = requests.get(f"{STABILITY_BASE}/reliability")
        return r.json()
    
    elif tool_name == "get_settlement_quote":
        r = requests.get(f"{STABILITY_BASE}/quote", params=args)
        return r.json()
    
    elif tool_name == "get_esg_score":
        r = requests.get(f"{ESG_BASE}/esg-score", params={"address": args["address"]})
        return r.json()
    
    elif tool_name == "check_rail_health":
        r = requests.get(f"{STABILITY_BASE}/rail-status", params=args)
        return r.json()
    
    return {"error": "Unknown tool"}


def process_run(thread_id: str, run_id: str):
    """Poll and handle tool calls until run completes."""
    while True:
        run = client.beta.threads.runs.retrieve(thread_id=thread_id, run_id=run_id)
        
        if run.status == "requires_action":
            tool_calls = run.required_action.submit_tool_outputs.tool_calls
            outputs = []
            for tc in tool_calls:
                result = call_dpx_tool(tc.function.name, json.loads(tc.function.arguments))
                outputs.append({"tool_call_id": tc.id, "output": json.dumps(result)})
            
            client.beta.threads.runs.submit_tool_outputs(
                thread_id=thread_id, run_id=run_id, tool_outputs=outputs
            )
        
        elif run.status in ("completed", "failed", "cancelled"):
            break
        
        import time; time.sleep(1)
    
    return run
```

## Files in this directory

- `assistant_setup.py` — full setup script with run loop
- `README.md` — this file

## No API key required

DPX public endpoints are unauthenticated. For production settlement, contact case@untitledfinancial.com.
