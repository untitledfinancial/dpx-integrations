# DPX Protocol — Zapier Integration Guide

DPX exposes REST endpoints that Zapier can call via **Webhooks by Zapier** (no custom app required).
Below are the three most useful Zaps for B2B treasury workflows.

---

## Prerequisites

- Zapier account with Webhooks by Zapier (available on paid plans)
- DPX API key (set as a stored value in Zapier Storage)
- Counterparty wallet address available in the triggering record

---

## Zap 1 — Pre-Settlement Oracle Check Before Large Invoice Payment

**Trigger:** Invoice marked "Approved" in QuickBooks / NetSuite / Xero (or webhook from your ERP)

**Actions (sequential):**

### Step 1 — GET DPX Oracle
- Action app: **Webhooks by Zapier**
- Action event: **GET**
- URL: `https://stability.untitledfinancial.com/reliability`
- Headers: `Accept: application/json`
- *(No API key needed — oracle is free)*

### Step 2 — Filter: Only proceed if oracle is not CRITICAL
- Action app: **Filter by Zapier**
- Condition: Oracle response `status` does NOT exactly match `CRITICAL`

### Step 3 — POST Settlement Quote
- Action app: **Webhooks by Zapier**
- Action event: **POST**
- URL: `https://api.untitledfinancial.com/v1/settlement/quote`
- Headers:
  - `Accept: application/json`
  - `Content-Type: application/json`
  - `X-DPX-API-Key: {{your_api_key}}`
- Data (JSON):
  ```json
  {
    "amountUsd": "{{invoice_amount}}",
    "destinationCurrency": "{{invoice_currency}}",
    "counterpartyWallet": "{{counterparty_wallet}}"
  }
  ```

### Step 4 — Create record in Notion / Airtable / Google Sheets
- Log oracle status, ESG score, compliance status, and DPX quote ID
- For audit trail purposes

---

## Zap 2 — ESG + Compliance Screen on New Customer

**Trigger:** New customer added in Stripe (via Stripe Zapier app)

**Actions:**

### Step 1 — GET ESG Score
- **Webhooks by Zapier** → GET
- URL: `https://esg.untitledfinancial.com/esg-score?address={{customer_wallet_metadata}}`
- Headers: `X-DPX-API-Key: {{your_api_key}}`

### Step 2 — GET Compliance Screen
- **Webhooks by Zapier** → GET
- URL: `https://compliance.untitledfinancial.com/screen?address={{customer_wallet_metadata}}`
- Headers: `X-DPX-API-Key: {{your_api_key}}`

### Step 3 — Filter: Flag if compliance BLOCKED or sanctions match
- Filter condition: Compliance `status` = `BLOCKED` OR `sanctionsMatch` = `true`
- If true → proceed to Step 4

### Step 4 (blocked path) — Post to Slack / Teams channel
- Post message to `#compliance-alerts`:
  ```
  🚨 DPX Compliance Block
  Customer: {{customer_name}}
  Wallet: {{customer_wallet}}
  Status: {{compliance_status}}
  AML Score: {{aml_score}}
  Sanctions: {{sanctions_match}}
  ```

---

## Zap 3 — Daily Settlement Rail Health Report

**Trigger:** Schedule by Zapier → every weekday at 07:00

**Actions:**

### Step 1 — GET Oracle Status
- **Webhooks by Zapier** → GET `https://stability.untitledfinancial.com/reliability`

### Step 2 — GET USD-EUR Rail
- **Webhooks by Zapier** → GET `https://stability.untitledfinancial.com/rail-status?corridor=USD-EUR`

### Step 3 — GET USD-GBP Rail
- Same as Step 2 but `corridor=USD-GBP`

### Step 4 — GET FX Conditions
- **Webhooks by Zapier** → GET `https://stability.untitledfinancial.com/fx-intelligence`

### Step 5 — Post summary to Slack / Teams / Google Chat
```
DPX Daily Settlement Report — {{today}}
Oracle: {{oracle_status}} ({{oracle_score}}/100)
USD-EUR: {{usd_eur_status}}
USD-GBP: {{usd_gbp_status}}
FX Stress: {{fx_stress}}
```

---

## Storing Your API Key in Zapier

Use **Zapier Storage** (Beta) or **Code by Zapier** with environment-style storage:
1. Add a "Formatter by Zapier" step early in the Zap
2. Use "Text → Replace" to inject the key from a stored Zapier credential
3. Never paste the key directly into URL fields (it appears in Zap history)

---

## Notes

- DPX oracle endpoint (`/reliability`) requires **no API key** — safe to call from any Zap without credential handling
- All other endpoints require `X-DPX-API-Key` in headers
- Zapier Webhooks has a 30-second timeout — DPX endpoints respond in <2 seconds
- For sequential pre-settlement checks (oracle → ESG → compliance → quote → execute), use Zapier's multi-step Zap with filters at each compliance gate

Docs: https://docs.untitledfinancial.com/integrations/zapier
