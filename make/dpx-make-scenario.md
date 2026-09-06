# DPX Protocol — Make (Integromat) Integration Guide

Make supports HTTP modules that connect directly to DPX REST endpoints.
No custom app required — use the **HTTP → Make a Request** module.

---

## Scenario 1 — Stripe Invoice → DPX Pre-Settlement Check → Execute

**Ideal for:** Automatically routing approved invoices through DPX before payment execution.

### Module 1: Stripe — Watch Events
- Event type: `invoice.finalized` or `invoice.paid`
- Filter: `amount_due >= 10000` (only route large invoices)

### Module 2: HTTP — DPX Oracle Check
- Method: GET
- URL: `https://stability.untitledfinancial.com/reliability`
- Headers: `Accept: application/json`
- Parse response: Yes

**Output variables:** `oracle.status`, `oracle.score`

### Module 3: Router (branching on oracle status)

**Route A** (`oracle.status = CRITICAL`):
→ Module 3a: HTTP — POST to your ERP webhook to flag invoice for manual review
→ Stop

**Route B** (any other status):
→ Continue to ESG check

### Module 4: HTTP — ESG Score
- Method: GET
- URL: `https://esg.untitledfinancial.com/esg-score`
- Query string: `address={{invoice.metadata.counterparty_wallet}}`
- Headers: `X-DPX-API-Key: {{your_api_key}}`

### Module 5: HTTP — Compliance Screen
- Method: GET
- URL: `https://compliance.untitledfinancial.com/screen`
- Query string: `address={{invoice.metadata.counterparty_wallet}}`
- Headers: `X-DPX-API-Key: {{your_api_key}}`

### Module 6: Filter — Compliance Gate
- Condition: `compliance.status` ≠ `BLOCKED` AND `compliance.sanctionsMatch` ≠ `true`
- If condition fails → stop (creates error record)

### Module 7: HTTP — Get DPX Quote
- Method: POST
- URL: `https://api.untitledfinancial.com/v1/settlement/quote`
- Body type: JSON
```json
{
  "amountUsd": {{invoice.amount_due / 100}},
  "destinationCurrency": "{{invoice.metadata.destination_currency}}",
  "counterpartyWallet": "{{invoice.metadata.counterparty_wallet}}"
}
```
- Headers: `X-DPX-API-Key: {{your_api_key}}` + `Content-Type: application/json`

### Module 8: HTTP — Execute Settlement
- Method: POST
- URL: `https://api.untitledfinancial.com/v1/settlement/execute`
- Body type: JSON
```json
{
  "quoteId": "{{module7.quoteId}}",
  "senderWallet": "{{your_sender_wallet}}",
  "recipientWallet": "{{invoice.metadata.counterparty_wallet}}",
  "reference": "{{invoice.id}}"
}
```

### Module 9: Google Sheets / Airtable — Append Audit Row
Columns: `invoice_id`, `settlement_id`, `tx_hash`, `oracle_status`, `esg_score`, `compliance_status`, `fee_pct`, `timestamp`

---

## Scenario 2 — Daily Slack Settlement Health Digest

**Trigger:** Make Scheduler → every weekday at 07:00

### Modules:
1. **HTTP GET** `https://stability.untitledfinancial.com/reliability`
2. **HTTP GET** `https://stability.untitledfinancial.com/rail-status?corridor=USD-EUR`
3. **HTTP GET** `https://stability.untitledfinancial.com/fx-intelligence`
4. **Slack — Create a Message** (or HTTP POST to Slack webhook):
```
*DPX Daily Settlement Status*
Oracle: {{1.status}} ({{1.score}}/100)
USD-EUR: {{2.[0].status}}
FX Stress: {{3.stressLevel}}
{{3.summary}}
```

---

## Scenario 3 — New B2B Customer → Counterparty Profile

**Trigger:** Stripe — Watch Customers (new customer created)

### Modules:
1. **Filter:** Customer `metadata.customer_type` = `business`
2. **HTTP GET** ESG score for `metadata.dpx_counterparty_wallet`
3. **HTTP GET** Compliance screen for same wallet
4. **Router:**
   - BLOCKED → Slack alert to `#compliance` channel
   - CLEAR/REVIEW → Airtable — Update customer record with ESG and compliance scores

---

## API Key Handling in Make

1. Go to **Organization → Environment Variables** in Make
2. Add `DPX_API_KEY` as an environment variable
3. Reference as `{{env.DPX_API_KEY}}` in any HTTP module header field
4. Never hardcode the key in scenario JSON (it will be visible in version history)

---

## Error Handling

Add an **Error Handler** route to every HTTP module:
- On `Error` → HTTP POST to your monitoring webhook with `{{error.message}}`
- Make retries: set to 3 attempts, 60-second interval for transient network errors
- DPX oracle timeout: <2 seconds. If >5 seconds, treat as transient and retry.

Docs: https://docs.untitledfinancial.com/integrations/make
