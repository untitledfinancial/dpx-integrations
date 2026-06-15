# DPX — n8n Integration

Use DPX oracle and settlement tools inside n8n workflows via HTTP Request nodes.

## Quick setup (no plugin required)

n8n's built-in HTTP Request node connects to DPX immediately — no community node install needed.

### Settlement pre-check workflow

1. **HTTP Request** → `GET https://stability.untitledfinancial.com/reliability`
2. **IF node** → `{{ $json.status === 'STABLE' }}`
   - True → continue
   - False → send Slack alert, stop
3. **HTTP Request** → `GET https://esg.untitledfinancial.com/esg-score?address={{ $json.counterpartyWallet }}`
4. **HTTP Request** → `GET https://stability.untitledfinancial.com/quote?amountUsd={{ $json.amount }}&esgScore={{ $json.score }}`
5. **Send Email / Slack** → post quote summary

### Import pre-built nodes

Import the node configs from `dpx-nodes.json` into your n8n workflow:

1. Open your workflow
2. Press `Ctrl+Shift+V` (or `Cmd+Shift+V` on Mac) to open the Import dialog
3. Paste the JSON from `dpx-nodes.json`

## Endpoints

| Name | URL | Method |
|---|---|---|
| Oracle stability | `https://stability.untitledfinancial.com/reliability` | GET |
| Fee quote | `https://stability.untitledfinancial.com/quote` | GET |
| ESG score | `https://esg.untitledfinancial.com/esg-score` | GET |
| Rail health | `https://stability.untitledfinancial.com/rail-status` | GET |
| Settlement clearance | `https://api.untitledfinancial.com/integration/verify` | POST |

## Example: Daily treasury briefing automation

Trigger: **Schedule Trigger** → every morning at 7am

Nodes:
1. DPX: Oracle Stability Check
2. DPX: Rail Health (corridor = SEPA)
3. DPX: Rail Health (corridor = FedACH)
4. **Merge** → combine results
5. **Gmail / Slack** → send briefing

## No API key required

Public DPX endpoints are unauthenticated. Live settlement execution requires an API key — contact case@untitledfinancial.com.
