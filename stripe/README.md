# DPX + Stripe Integration

Stripe and DPX are complementary rails. Stripe owns the consumer and card layer. DPX handles cross-border B2B settlement when card rails hit their ceiling.

## Three integration patterns

---

### Pattern 1 — Combined AI agent (`agent-toolkit.py`)

The Stripe Agent Toolkit and DPX tools run in the same agent. The agent routes automatically:

- Subscription, card charge, invoice, refund → Stripe
- Cross-border B2B settlement, >$10K, cross-currency → DPX

```
User: "Send €850,000 to our German supplier"
Agent: [calls dpx_oracle_check] [calls dpx_settlement_quote] → routes via DPX

User: "Charge the customer's card $299 for this month"
Agent: [calls Stripe create_payment_intent] → routes via Stripe
```

**Setup:**
```bash
pip install stripe-agent-toolkit openai requests
export OPENAI_API_KEY=...
export STRIPE_SECRET_KEY=...
python agent-toolkit.py
```

---

### Pattern 2 — Stripe webhook → DPX settlement (`webhook-bridge.js`)

Stripe fires a `payment_intent.succeeded` or `invoice.paid` event. This Cloudflare Worker catches it, runs a DPX oracle check, gets a fee quote, and queues the cross-border disbursement.

**Use case:** Platform receives USD via Stripe card payment → disburses EUR to a European supplier via DPX.

**Deploy:**
```bash
wrangler deploy webhook-bridge.js
```

**Set secrets:**
```bash
wrangler secret put STRIPE_WEBHOOK_SECRET
wrangler secret put DPX_API_KEY
```

**Wire up in Stripe:**
1. Stripe Dashboard → **Developers** → **Webhooks** → **Add endpoint**
2. URL: `https://your-worker.workers.dev/stripe/webhook`
3. Events: `payment_intent.succeeded`, `invoice.paid`

**Flag payments for DPX routing** when creating the payment intent:
```python
stripe.PaymentIntent.create(
    amount=85000000,  # $850,000 in cents
    currency="usd",
    metadata={
        "dpx_route": "true",
        "counterparty_wallet": "0xSupplierWallet",
        "target_currency": "EUR",
        "esg_score": "82"
    }
)
```

---

### Pattern 3 — Stripe Connect + DPX payout (`connect-payout.py`)

For marketplaces: collect from buyers via Stripe Connect, disburse to international suppliers via DPX instead of Stripe's native payouts.

**Why not just use Stripe Connect payouts?**
- Stripe Connect payouts require suppliers to have Stripe accounts
- Stripe doesn't reach many markets (Southeast Asia, LatAm, Africa)
- Stripe Connect charges 0.25% + $2 per payout — adds up at scale
- No compliance oracle, no ESG scoring, no settlement corridor health checks

**Use case:** Freight marketplace, legal services platform, B2B SaaS with international revenue share.

```bash
pip install stripe requests
export STRIPE_SECRET_KEY=...
export DPX_API_KEY=...
python connect-payout.py
```

---

## Routing decision logic

```
Is this a card payment for a consumer or SMB?
  └─ Yes → Stripe

Is this B2B, cross-border, or >$10K?
  └─ Yes → DPX
       ├─ Run oracle check first
       ├─ Get ESG score for counterparty
       ├─ Get fee quote
       └─ Execute settlement
```

---

## Endpoints used

| Service | URL |
|---|---|
| DPX oracle | `https://stability.untitledfinancial.com/reliability` |
| DPX quote | `https://stability.untitledfinancial.com/quote` |
| DPX ESG | `https://esg.untitledfinancial.com/esg-score` |
| DPX API | `https://api.untitledfinancial.com` |
| Stripe Agent Toolkit | `pip install stripe-agent-toolkit` |

## Contact

For DPX API key and settlement access: case@untitledfinancial.com
