# DPX — Relevance AI Integration

Add DPX settlement intelligence tools to any Relevance AI agent.

## Setup

### Create tools

1. Relevance AI dashboard → **Tools** → **Create Tool**
2. Select **API Tool**
3. For each tool in `tool-config.json`:
   - Set the name, description, URL, method, and params as specified
   - Click **Test** to verify the endpoint responds
   - **Save**

### Add tools to your agent

1. Go to **Agents** → your agent → **Edit**
2. **Tools** tab → **Add Tool** → select each DPX tool
3. Update the agent's system prompt (see below)

## System prompt addition

```
You have access to DPX Protocol tools for treasury settlement intelligence:

- DPX Oracle Stability Check: always run first — confirms market conditions
- DPX Fee Quote: binding fee breakdown for any settlement amount
- DPX ESG Score: counterparty environmental and governance rating
- DPX Rail Health: live status of payment corridors

Standard settlement workflow:
1. Run Oracle Stability Check — pause if UNSTABLE
2. Run ESG Score for the counterparty if wallet address is known
3. Run Fee Quote with amount, FX flag, and ESG score
4. Present the net amount and fee breakdown clearly
```

## Available tools

| Tool | Endpoint |
|---|---|
| DPX Oracle Stability Check | `stability.untitledfinancial.com/reliability` |
| DPX Fee Quote | `stability.untitledfinancial.com/quote` |
| DPX ESG Score | `esg.untitledfinancial.com/esg-score` |
| DPX Rail Health | `stability.untitledfinancial.com/rail-status` |

## No API key required

All tools above are publicly accessible. For settlement execution, contact case@untitledfinancial.com.
