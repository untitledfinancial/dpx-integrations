# DPX — Vapi Integration

Connect DPX tools to any Vapi voice agent in minutes.

## Setup

1. Go to [vapi.ai](https://vapi.ai) → **Tools** → **Create Tool** → **Function**
2. Paste each tool definition from `tool-definitions.json`
3. Set **Server URL** to the DPX endpoint listed in each tool
4. Add the tools to your assistant in **Assistants** → your assistant → **Tools**

## Available tools

| Tool | Endpoint | What it does |
|---|---|---|
| `check_settlement_conditions` | `stability.untitledfinancial.com/reliability` | Oracle status — STABLE / CAUTION / UNSTABLE |
| `get_settlement_quote` | `stability.untitledfinancial.com/quote` | Binding fee quote with breakdown |
| `get_esg_score` | `esg.untitledfinancial.com/esg-score` | Counterparty ESG score 0–100 |
| `check_rail_health` | `stability.untitledfinancial.com/rail-status` | Payment rail / corridor health |

## Example system prompt

```
You are a DPX treasury agent. You help treasury teams route settlements efficiently.

Workflow for any settlement request:
1. Call check_settlement_conditions — if UNSTABLE, advise the caller to wait
2. If a counterparty wallet is provided, call get_esg_score
3. Call get_settlement_quote with amount, FX flag, and ESG score
4. Read back the total fee, net amount, and quote expiry clearly
5. Ask for confirmation before proceeding

Speak in clear, plain language. Never provide investment advice.
```

## Webhook logging (optional)

In Vapi → Assistants → your assistant → **Server**, set the server URL to:
```
https://api.untitledfinancial.com/vapi/webhook
```
This routes post-call summaries into DPX conversation intelligence.

## Notes

- DPX public endpoints require no API key
- Authenticated endpoints (`settlement.execute`) require `DPX-API-Key` header
- For real-money settlement, contact case@untitledfinancial.com
