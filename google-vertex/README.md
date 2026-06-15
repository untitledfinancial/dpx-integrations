# DPX — Google Vertex AI Integration

Connect DPX to Gemini models via Vertex AI Extensions or Vertex AI Agent Builder.

## Option A — Vertex AI Extensions (recommended for Gemini models)

### 1. Upload the OpenAPI spec to GCS

```bash
gsutil cp ../amazon-bedrock/openapi-bedrock.yaml gs://YOUR_BUCKET/dpx-openapi.yaml
```

### 2. Deploy the extension

```bash
gcloud ai extensions create \
  --display-name="DPX Protocol" \
  --description="DPX settlement rail — oracle, quotes, ESG, rail health" \
  --manifest-name=dpx_protocol \
  --open-api-gcs-uri=gs://YOUR_BUCKET/dpx-openapi.yaml \
  --project=YOUR_PROJECT \
  --region=us-central1
```

Or import manually: **Vertex AI Studio** → **Extensions** → **Create** → **Import OpenAPI spec from GCS**

### 3. Add to your agent system instruction

```
You have access to DPX Protocol extension tools:

Before processing any treasury or settlement request:
1. Call getOracleReliability — halt if UNSTABLE
2. Call getEsgScore with the counterparty wallet
3. Call getSettlementQuote with amount, FX flag, and ESG score
4. Summarise the fee breakdown and net amount clearly
```

---

## Option B — Vertex AI Agent Builder (Conversational)

1. **Agent Builder** → **Create Agent** → **Conversational agent**
2. **Tools** → **Create Tool** → **OpenAPI**
3. Paste: `https://api.untitledfinancial.com/openapi.json`
4. Enable all 5 tools
5. Add the system prompt above

---

## Available tools

| Tool | Endpoint |
|---|---|
| `getOracleReliability` | `stability.untitledfinancial.com/reliability` |
| `getSettlementQuote` | `stability.untitledfinancial.com/quote` |
| `getEsgScore` | `esg.untitledfinancial.com/esg-score` |
| `getRailStatus` | `stability.untitledfinancial.com/rail-status` |
| `getHealth` | `api.untitledfinancial.com/health` |

## Notes

- Vertex AI Extensions require the OpenAPI spec in GCS
- Agent Builder can import directly from the DPX OpenAPI URL
- No API key required for public intelligence endpoints
- Contact case@untitledfinancial.com for settlement execution access
