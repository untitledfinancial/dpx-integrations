# DPX — Salesforce Agentforce Integration

Connect DPX settlement intelligence to Salesforce Agentforce agents via External Services and Flow.

---

## Option A — External Services (recommended)

Salesforce External Services imports an OpenAPI spec and auto-generates Apex invocable actions.

### 1. Register DPX as an External Service

1. Setup → **External Services** → **New External Service**
2. Name: `DPXProtocol`
3. Select **Named Credential** → create a new one:
   - URL: `https://api.untitledfinancial.com`
   - Auth: **No Authentication**
4. Service Schema: **URL** → paste `https://api.untitledfinancial.com/openapi.json`
5. **Save** → Salesforce imports all endpoints as invocable actions

### 2. Use in Flow Builder

1. **Flow Builder** → your flow → **New Action** → **External Service**
2. Select **DPXProtocol** → choose action (e.g., `getSettlementQuote`)
3. Map input variables (amountUsd, hasFx, esgScore)
4. Store output → use in email, screen, or decision node

### 3. Use in Agentforce

1. **Agent Studio** → your agent → **Actions** → **Add Action**
2. Select **Flow** → your DPX flow
3. The agent can now call it via natural language: "Get a fee quote for $500,000"

---

## Option B — Apex HTTP callout

For direct integration without External Services:

```apex
public class DPXClient {
    
    public static Map<String, Object> getOracleStatus() {
        HttpRequest req = new HttpRequest();
        req.setEndpoint('https://stability.untitledfinancial.com/reliability');
        req.setMethod('GET');
        req.setHeader('Accept', 'application/json');
        
        Http http = new Http();
        HttpResponse res = http.send(req);
        
        return (Map<String, Object>) JSON.deserializeUntyped(res.getBody());
    }
    
    public static Map<String, Object> getQuote(Decimal amountUsd, Boolean hasFx, Decimal esgScore) {
        HttpRequest req = new HttpRequest();
        String url = 'https://stability.untitledfinancial.com/quote'
            + '?amountUsd=' + amountUsd
            + '&hasFx=' + hasFx
            + '&esgScore=' + esgScore;
        req.setEndpoint(url);
        req.setMethod('GET');
        req.setHeader('Accept', 'application/json');
        
        Http http = new Http();
        HttpResponse res = http.send(req);
        
        return (Map<String, Object>) JSON.deserializeUntyped(res.getBody());
    }
}
```

Add `api.untitledfinancial.com`, `stability.untitledfinancial.com`, and `esg.untitledfinancial.com` to **Setup → Remote Site Settings**.

---

## Agentforce system prompt addition

```
You have access to DPX Protocol actions for treasury intelligence.

When a user asks about settlement pricing or conditions:
1. Run DPX Oracle Check — report status
2. If a counterparty wallet is known, run DPX ESG Score
3. Run DPX Fee Quote with amount and ESG score
4. Summarise: oracle status, ESG standing, fee breakdown, net amount
```

---

## Available endpoints

| Purpose | URL |
|---|---|
| Oracle stability | `https://stability.untitledfinancial.com/reliability` |
| Fee quote | `https://stability.untitledfinancial.com/quote` |
| ESG score | `https://esg.untitledfinancial.com/esg-score` |
| Rail health | `https://stability.untitledfinancial.com/rail-status` |
| Full OpenAPI spec | `https://api.untitledfinancial.com/openapi.json` |

For live settlement execution, contact case@untitledfinancial.com.
