# DPX — GPT Actions Integration

Connect DPX to any Custom GPT in under 2 minutes.

## Setup

1. Go to [chat.openai.com](https://chat.openai.com) → **Explore GPTs** → **Create**
2. In the **Configure** tab, scroll to **Actions** → **Create new action**
3. Select **Import from URL** and paste:
   ```
   https://api.untitledfinancial.com/openapi.json
   ```
4. OpenAI will auto-import all available DPX tools
5. Set **Authentication**: None (DPX free endpoints require no auth)
6. Click **Save**

## Available tools in the GPT

| Tool | What it does |
|---|---|
| `getSettlementQuote` | Live fee quote — core, FX, ESG, all-in rate, net amount |
| `getEsgScore` | Live ESG score for any wallet address |
| `getOracleReliability` | Stability status (STABLE/CAUTION/UNSTABLE) + score |
| `getHealth` | Oracle liveness |
| `getManifest` | Full protocol discovery — contracts, endpoints, fee structure |

## Example system prompt for your GPT

```
You are a DPX treasury assistant. You can check settlement conditions,
get live fee quotes, and verify counterparty ESG standing.

Before quoting any settlement:
1. Call getOracleReliability to confirm conditions are STABLE
2. Call getEsgScore for the counterparty if a wallet is provided
3. Call getSettlementQuote with amount, cross-currency flag, and ESG score
4. Present the fee breakdown clearly

If oracle returns CAUTION: note it and ask whether to proceed.
If UNSTABLE: advise against settling and suggest retrying later.

Do not provide investment advice. Stick to factual DPX protocol data.
```

## OpenAPI spec URL

```
https://api.untitledfinancial.com/openapi.json
```

Also see `openapi-action.yaml` in this directory for a trimmed GPT-Actions-optimised version.
