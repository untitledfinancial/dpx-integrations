/**
 * DPX + Stripe Webhook Bridge
 *
 * Deploy as a Cloudflare Worker (or any Node server).
 * Stripe sends payment events → this worker routes to DPX settlement.
 *
 * Use case: a platform receives USD via Stripe, needs to disburse EUR
 * to a European supplier via DPX cross-border settlement.
 *
 * Setup:
 *   1. Add to wrangler.toml or set as environment secrets:
 *        STRIPE_WEBHOOK_SECRET  — from Stripe Dashboard → Webhooks
 *        DPX_API_KEY            — your DPX integration key
 *        DPX_TREASURY_ADDRESS   — your DPX executor wallet
 *   2. Set Stripe webhook endpoint to: https://your-worker.workers.dev/stripe/webhook
 *   3. Subscribe to events: payment_intent.succeeded, invoice.paid
 */

const DPX_API      = 'https://api.untitledfinancial.com';
const DPX_STABILITY = 'https://stability.untitledfinancial.com';

// ── Stripe signature verification ─────────────────────────────────────────────

async function verifyStripeSignature(body, sigHeader, secret) {
  const parts    = sigHeader.split(',');
  const timestamp = parts.find(p => p.startsWith('t=')).slice(2);
  const v1sig     = parts.find(p => p.startsWith('v1=')).slice(3);

  const payload   = `${timestamp}.${body}`;
  const key       = await crypto.subtle.importKey(
    'raw', new TextEncoder().encode(secret),
    { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']
  );
  const sig       = await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(payload));
  const computed  = Array.from(new Uint8Array(sig))
    .map(b => b.toString(16).padStart(2, '0')).join('');

  if (computed !== v1sig) throw new Error('Invalid Stripe signature');

  // Reject events older than 5 minutes
  if (Date.now() / 1000 - Number(timestamp) > 300) throw new Error('Stripe event expired');
}

// ── DPX oracle pre-check ──────────────────────────────────────────────────────

async function checkDpxOracle() {
  const res = await fetch(`${DPX_STABILITY}/reliability`);
  return res.json();
}

async function getDpxQuote(amountUsd, hasFx, esgScore) {
  const params = new URLSearchParams({ amountUsd, hasFx, esgScore });
  const res = await fetch(`${DPX_STABILITY}/quote?${params}`);
  return res.json();
}

// ── Event handlers ────────────────────────────────────────────────────────────

async function handlePaymentSucceeded(event, env) {
  const intent = event.data.object;
  const amountUsd = intent.amount / 100; // Stripe amounts are in cents

  // Only route to DPX if this is a B2B cross-border disbursement
  // Check metadata set by your platform when creating the payment intent:
  //   metadata: { dpx_route: "true", counterparty_wallet: "0x...", target_currency: "EUR" }
  const meta = intent.metadata || {};
  if (meta.dpx_route !== 'true') {
    return { skipped: true, reason: 'not flagged for DPX routing' };
  }

  // 1. Oracle pre-check
  const oracle = await checkDpxOracle();
  if (oracle.status === 'UNSTABLE') {
    // Log for retry — do not drop the settlement
    console.error('DPX oracle UNSTABLE — queuing for retry', { intentId: intent.id, oracle });
    return { queued: true, oracle };
  }

  // 2. Get fee quote
  const hasFx = meta.target_currency && meta.target_currency !== 'USD';
  const quote = await getDpxQuote(amountUsd, hasFx, meta.esg_score || 75);

  // 3. Log quote and intent for settlement execution
  // In production: store in D1/KV and trigger settlement.execute via DPX API
  console.log('DPX settlement queued', {
    stripeIntentId: intent.id,
    amountUsd,
    quote,
    counterpartyWallet: meta.counterparty_wallet,
    targetCurrency: meta.target_currency,
  });

  return {
    status: 'queued',
    stripeIntentId: intent.id,
    amountUsd,
    oracleStatus: oracle.status,
    quote,
  };
}

async function handleInvoicePaid(event, env) {
  const invoice = event.data.object;
  const meta    = invoice.metadata || {};

  // Route to DPX only if invoice is tagged for cross-border disbursement
  if (meta.dpx_route !== 'true') return { skipped: true };

  const amountUsd = invoice.amount_paid / 100;
  const oracle    = await checkDpxOracle();

  return {
    status: oracle.status === 'UNSTABLE' ? 'queued_pending_oracle' : 'queued',
    invoiceId: invoice.id,
    amountUsd,
    oracleStatus: oracle.status,
  };
}

// ── Main handler ──────────────────────────────────────────────────────────────

export default {
  async fetch(request, env) {
    if (request.method !== 'POST') {
      return new Response('Method not allowed', { status: 405 });
    }

    const body      = await request.text();
    const sigHeader = request.headers.get('stripe-signature');

    try {
      await verifyStripeSignature(body, sigHeader, env.STRIPE_WEBHOOK_SECRET);
    } catch (e) {
      return new Response(JSON.stringify({ error: e.message }), { status: 400 });
    }

    const event  = JSON.parse(body);
    let result;

    switch (event.type) {
      case 'payment_intent.succeeded':
        result = await handlePaymentSucceeded(event, env);
        break;
      case 'invoice.paid':
        result = await handleInvoicePaid(event, env);
        break;
      default:
        result = { skipped: true, eventType: event.type };
    }

    return new Response(JSON.stringify(result), {
      status: 200,
      headers: { 'Content-Type': 'application/json' }
    });
  }
};
