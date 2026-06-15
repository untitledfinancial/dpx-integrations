# DPX — Amazon Bedrock Integration

Add DPX settlement intelligence as an Action Group in any Amazon Bedrock agent.

## Files

- `openapi-bedrock.yaml` — OpenAPI 3.0 spec (Bedrock requires 3.0, not 3.1)
- `action-group.json` — Action Group config skeleton

## Setup

### 1. Upload the OpenAPI spec to S3

```bash
aws s3 cp openapi-bedrock.yaml s3://YOUR_BUCKET/dpx-openapi.yaml
```

Make sure your Bedrock agent's IAM role has `s3:GetObject` on that bucket.

### 2. Create the Action Group

1. AWS Console → **Amazon Bedrock** → **Agents** → your agent → **Edit**
2. Scroll to **Action groups** → **Add**
3. Action group name: `DPXProtocol`
4. Action group executor: **Return control** (agent receives data and decides next step)
5. Action group schema: **Amazon S3 location**
   - Bucket: your bucket
   - Object key: `dpx-openapi.yaml`
6. **Save** → **Prepare** → **Deploy**

### 3. Add to system prompt

```
You have access to DPX Protocol tools for treasury settlement intelligence.

For any settlement request:
1. Call getOracleReliability to confirm STABLE conditions
2. Call getEsgScore with the counterparty wallet address
3. Call getSettlementQuote with amount, cross-currency flag (hasFx), and ESG score
4. Return the fee breakdown and net recipient amount to the user

If oracle returns CAUTION, note it and ask whether to proceed.
If UNSTABLE, advise against settling until conditions improve.
```

## Available tools

| operationId | What it does |
|---|---|
| `getSettlementQuote` | Binding fee quote — core, FX, ESG, net amount |
| `getEsgScore` | Counterparty ESG score 0–100 |
| `getOracleReliability` | Stability status STABLE / CAUTION / UNSTABLE |
| `getRailStatus` | Payment corridor health (SEPA, FedACH, PIX, etc.) |
| `getHealth` | Oracle liveness |

## Authentication

DPX public endpoints require no API key. For live settlement execution (`settlement.execute`), contact case@untitledfinancial.com.

## Notes

- Bedrock requires OpenAPI 3.0 (not 3.1) — `openapi-bedrock.yaml` uses 3.0.0
- `RETURN_CONTROL` executor means Bedrock returns function call results to your orchestration code before responding to the user — recommended for production
- Alternatively, use Lambda executor to have Bedrock call DPX directly
