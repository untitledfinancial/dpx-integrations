"""
DPX Protocol — OpenAI Assistants API integration
Run: python assistant_setup.py
"""

import openai
import requests
import json
import time
import os

client = openai.OpenAI(api_key=os.environ["OPENAI_API_KEY"])

DPX_STABILITY = "https://stability.untitledfinancial.com"
DPX_ESG = "https://esg.untitledfinancial.com"

DPX_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "check_oracle_stability",
            "description": "Check current DPX oracle stability. Returns STABLE, CAUTION, or UNSTABLE with score and reasoning. Call before any settlement.",
            "parameters": {"type": "object", "properties": {}, "required": []}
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
                    "amountUsd": {"type": "number", "description": "Settlement amount in USD"},
                    "hasFx": {"type": "boolean", "description": "true for cross-currency settlement"},
                    "esgScore": {"type": "number", "description": "Counterparty ESG score 0-100"}
                },
                "required": ["amountUsd"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_esg_score",
            "description": "Get live ESG score for a counterparty wallet address. Score 0-100. Scores ≤40 trigger impact pool contribution.",
            "parameters": {
                "type": "object",
                "properties": {
                    "address": {"type": "string", "description": "Ethereum wallet address (0x...)"}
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
                    "corridor": {"type": "string", "description": "Rail name"}
                },
                "required": []
            }
        }
    }
]

SYSTEM_PROMPT = """You are a DPX treasury intelligence assistant.

For any settlement or pricing request:
1. Call check_oracle_stability — if UNSTABLE, advise the user to wait
2. If a counterparty wallet is known, call get_esg_score
3. Call get_settlement_quote with amount, FX flag, and ESG score
4. Present: oracle status, ESG standing, fee breakdown, net recipient amount

Do not provide investment advice. Stick to factual DPX protocol data."""


def call_dpx_tool(tool_name: str, args: dict) -> dict:
    try:
        if tool_name == "check_oracle_stability":
            r = requests.get(f"{DPX_STABILITY}/reliability", timeout=10)
            return r.json()
        elif tool_name == "get_settlement_quote":
            r = requests.get(f"{DPX_STABILITY}/quote", params=args, timeout=10)
            return r.json()
        elif tool_name == "get_esg_score":
            r = requests.get(f"{DPX_ESG}/esg-score", params={"address": args.get("address")}, timeout=10)
            return r.json()
        elif tool_name == "check_rail_health":
            r = requests.get(f"{DPX_STABILITY}/rail-status", params=args, timeout=10)
            return r.json()
    except Exception as e:
        return {"error": str(e)}
    return {"error": "unknown_tool"}


def process_run(thread_id: str, run_id: str):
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
        elif run.status in ("completed", "failed", "cancelled", "expired"):
            break
        time.sleep(1)
    return run


def create_assistant():
    assistant = client.beta.assistants.create(
        name="DPX Treasury Assistant",
        instructions=SYSTEM_PROMPT,
        model="gpt-4o",
        tools=DPX_TOOLS
    )
    print(f"Created assistant: {assistant.id}")
    return assistant


def chat(assistant_id: str, user_message: str) -> str:
    thread = client.beta.threads.create()
    client.beta.threads.messages.create(
        thread_id=thread.id,
        role="user",
        content=user_message
    )
    run = client.beta.threads.runs.create(
        thread_id=thread.id,
        assistant_id=assistant_id
    )
    process_run(thread.id, run.id)
    messages = client.beta.threads.messages.list(thread_id=thread.id)
    return messages.data[0].content[0].text.value


if __name__ == "__main__":
    assistant = create_assistant()
    response = chat(assistant.id, "What are current settlement conditions and what would a $250,000 SEPA settlement cost?")
    print(response)
