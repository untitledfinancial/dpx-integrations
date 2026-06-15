# DPX — Microsoft Power Automate Integration

Connect DPX to Power Automate flows via the HTTP connector. No custom connector required.

## Prerequisites

- Power Automate Premium (required for HTTP connector)
- Or Microsoft 365 E3/E5 plan with Power Automate included

---

## Setup: Custom Connector (optional, for team-wide use)

For teams wanting a named DPX connector in the UI:

1. Power Automate → **Data** → **Custom Connectors** → **New custom connector** → **Import an OpenAPI file**
2. Download: `https://api.untitledfinancial.com/openapi.json`
3. Name it **DPX Protocol**
4. Authentication: **No authentication** (public endpoints)
5. **Create connector** → **Test** → verify each action

---

## Quick start: HTTP actions

### Oracle stability check (before any settlement)

Add **HTTP** action:
- Method: `GET`
- URI: `https://stability.untitledfinancial.com/reliability`
- Parse response with **Parse JSON** using schema:
  ```json
  { "type": "object", "properties": { "status": {"type":"string"}, "score": {"type":"number"} } }
  ```

### Get settlement quote

Add **HTTP** action:
- Method: `GET`
- URI: `https://stability.untitledfinancial.com/quote?amountUsd=@{variables('Amount')}&esgScore=@{body('ESG_Score')?['score']}`

---

## Example flow: Settlement pre-approval automation

**Trigger:** When a new row is added to Excel / SharePoint list (settlement request)

**Flow:**
1. HTTP → Oracle stability check
2. Condition → `status eq 'STABLE'`
   - Yes: continue
   - No: Send approval email "Oracle CAUTION — hold settlement"
3. HTTP → ESG Score (counterparty wallet from row)
4. HTTP → Fee Quote (amount from row, esg score from step 3)
5. Parse JSON → extract feeTotal, netAmount
6. Post to Teams channel: "Settlement quote: $[amount], fee [feeTotal]%, net $[netAmount] — approve?"
7. Start approval → wait for response
8. If approved → trigger settlement via API

---

## Endpoints for HTTP actions

| Purpose | URL | Method |
|---|---|---|
| Oracle stability | `https://stability.untitledfinancial.com/reliability` | GET |
| Fee quote | `https://stability.untitledfinancial.com/quote` | GET |
| ESG score | `https://esg.untitledfinancial.com/esg-score?address={wallet}` | GET |
| Rail health | `https://stability.untitledfinancial.com/rail-status?corridor={rail}` | GET |
| Integration clearance | `https://api.untitledfinancial.com/integration/verify` | POST |

## Copilot Studio

If using Microsoft Copilot Studio (formerly Power Virtual Agents):

1. **Topics** → your topic → **Add node** → **Call an action** → **Create a flow**
2. Inside the Power Automate flow, use the HTTP connector as above
3. Return the fee quote or stability result as an output variable
4. In Copilot Studio, reference the output variable in the bot's message

For live settlement: contact case@untitledfinancial.com for API key.
