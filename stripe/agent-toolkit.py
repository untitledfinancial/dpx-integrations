"""
DPX + Stripe Agent Toolkit — combined agent
Stripe handles invoicing, subscriptions, and card billing.
DPX handles cross-border B2B settlement when card rails can't.

Install:
    pip install stripe-agent-toolkit openai requests

Run:
    OPENAI_API_KEY=... STRIPE_SECRET_KEY=... python agent-toolkit.py
"""

import os
import json
import time
import requests
import openai
from stripe_agent_toolkit.openai.toolkit import StripeAgentToolkit

# ── Clients ──────────────────────────────────────────────────────────────────

stripe_toolkit = StripeAgentToolkit(
    secret_key=os.environ["STRIPE_SECRET_KEY"],
    configuration={
        "actions": {
            "payment_links": {"create": True},
            "invoices":       {"create": True, "update": True},
            "customers":      {"create": True, "read": True},
            "subscriptions":  {"read": True},
            "refunds":        {"create": True},
        }
    }
)

openai_client = openai.OpenAI(api_key=os.environ["OPENAI_API_KEY"])

DPX_STABILITY = "https://stability.untitledfinancial.com"
DPX_ESG       = "https://esg.untitledfinancial.com"
DPX_API       = "https://api.untitledfinancial.com"

# ── DPX tools ────────────────────────────────────────────────────────────────

DPX_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "dpx_oracle_check",
            "description": (
                "Check current DPX macro stability before any cross-border B2B settlement. "
                "Returns STABLE, CAUTION, or UNSTABLE with score and reasoning. "
                "Use this when a payment exceeds $10,000 or crosses currency boundaries — "
                "Stripe handles domestic card payments, DPX handles cross-border treasury."
            ),
            "parameters": {"type": "object", "properties": {}, "required": []}
        }
    },
    {
        "type": "function",
        "function": {
            "name": "dpx_settlement_quote",
            "description": (
                "Get a binding DPX fee quote for a B2B cross-border settlement. "
                "Use when the payment is cross-currency or over $10,000 — situations where "
                "Stripe's card rails are not appropriate. Returns all-in fee rate and net amount."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "amountUsd": {"type": "number",  "description": "Settlement amount in USD"},
                    "hasFx":     {"type": "boolean", "description": "true for cross-currency"},
                    "esgScore":  {"type": "number",  "description": "Counterparty ESG score 0-100"}
                },
                "required": ["amountUsd"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "dpx_esg_score",
            "description": "Get live ESG score for a counterparty wallet address before DPX settlement.",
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
            "name": "dpx_rail_health",
            "description": "Check health of a payment corridor: SEPA, FedACH, PIX, SWIFT, CHAPS.",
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

# ── Tool router ───────────────────────────────────────────────────────────────

def call_dpx(name: str, args: dict) -> dict:
    try:
        if name == "dpx_oracle_check":
            return requests.get(f"{DPX_STABILITY}/reliability", timeout=10).json()
        if name == "dpx_settlement_quote":
            return requests.get(f"{DPX_STABILITY}/quote", params=args, timeout=10).json()
        if name == "dpx_esg_score":
            return requests.get(f"{DPX_ESG}/esg-score",
                                params={"address": args["address"]}, timeout=10).json()
        if name == "dpx_rail_health":
            return requests.get(f"{DPX_STABILITY}/rail-status", params=args, timeout=10).json()
    except Exception as e:
        return {"error": str(e)}
    return {"error": "unknown_dpx_tool"}

# ── Combined tool list ────────────────────────────────────────────────────────

all_tools = stripe_toolkit.get_tools() + DPX_TOOLS

SYSTEM_PROMPT = """You are a treasury and payments assistant with access to both
Stripe and DPX Protocol.

Routing logic:
- Consumer payments, card billing, subscriptions, invoices, refunds → use Stripe tools
- B2B cross-border settlement, large notional (>$10K), cross-currency → use DPX tools

DPX workflow for any B2B settlement:
1. dpx_oracle_check — confirm STABLE before proceeding
2. dpx_esg_score — if counterparty wallet is known
3. dpx_settlement_quote — get binding fee breakdown
4. Present net amount, fee rate, and quote expiry

Never recommend moving large corporate treasury via card rails.
Never provide investment advice."""

# ── Run loop ──────────────────────────────────────────────────────────────────

def run(user_message: str) -> str:
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user",   "content": user_message}
    ]

    while True:
        response = openai_client.chat.completions.create(
            model="gpt-4o",
            messages=messages,
            tools=all_tools,
            tool_choice="auto"
        )
        msg = response.choices[0].message

        if not msg.tool_calls:
            return msg.content

        messages.append(msg)

        for tc in msg.tool_calls:
            name = tc.function.name
            args = json.loads(tc.function.arguments)

            # Route to Stripe or DPX
            if name.startswith("dpx_"):
                result = call_dpx(name, args)
            else:
                result = stripe_toolkit.run(name, args)

            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": json.dumps(result)
            })


if __name__ == "__main__":
    # Example: agent decides whether to use Stripe or DPX based on payment type
    examples = [
        "Create a $299/month subscription for customer cus_abc123",
        "We need to send €850,000 to a supplier in Germany. What's the best route and cost?",
        "Refund invoice inv_xyz for $1,200",
        "Check if SEPA is healthy and quote a €2M cross-border settlement"
    ]
    for q in examples:
        print(f"\n>>> {q}")
        print(run(q))
