/**
 * DPX + Stripe Webhook Bridge
 *
 * Stripe fires payment_intent.succeeded or invoice.paid → this worker:
 *   1. Verifies the Stripe-Signature header (HMAC-SHA256)
 *   2. Checks DPX oracle status
 *   3. Calls DPX /flow-estimate to get full execution params (free, no auth)
 *   4. Stores the result in KV for audit and retry pickup
 *   5. Returns 200 immediately so Stripe doesn't retry
 *
 * DPX is sender-funded: the bridge returns execution params (routerAddress,
 * grossAmountRaw, quoteIdBytes32) — the platform executes on-chain itself.
 *
 * Required secrets (wrangler secret put):
 *   STRIPE_WEBHOOK_SECRET — from Stripe Dashboard → Developers → Webhooks → signing secret
 *
 * Flag payments for DPX routing by setting metadata on the PaymentIntent:
 *   metadata: {
 *     dpx_route:           "true",
 *     counterparty_wallet: "0xSupplierAddress",
 *     target_currency:     "EUR",   // optional — omit for USD→USD
 *     esg_score:           "82"     // optional — defaults to 75
 *   }
 */

// ── Stripe signature verification ─────────────────────────────────────────────

async function verifyStripeSignature(body, sigHeader, secret) {
  if (!sigHeader) throw new Error('Missing Stripe-Signature header');

  const parts     = sigHeader.split(',');
  const tPart     = parts.find(p => p.startsWith('t='));
  const v1Part    = parts.find(p => p.startsWith('v1='));
  if (!tPart || !v1Part) throw new Error('Malformed Stripe-Signature header');

  const timestamp = tPart.slice(2);
  const v1sig     = v1Part.slice(3);
  const payload   = `${timestamp}.${body}`;

  const key = await crypto.subtle.importKey(
    'raw', new TextEncoder().encode(secret),
    { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']
  );
  const sig      = await crypto.subtle.sign('HMAC', key, new TextEncoder().encode(payload));
  const computed = Array.from(new Uint8Array(sig))
    .map(b => b.toString(16).padStart(2, '0')).join('');

  if (computed !== v1sig) throw new Error('Invalid Stripe signature');

  // Reject events older than 5 minutes (replay protection)
  if (Date.now() / 1000 - Number(timestamp) > 300) throw new Error('Stripe event timestamp expired');
}

// ── DPX oracle check ──────────────────────────────────────────────────────────

async function checkOracle(env) {
  const res = await fetch(`${env.DPX_STABILITY_URL}/reliability`, {
    signal: AbortSignal.timeout(5000),
  });
  if (!res.ok) throw new Error(`Oracle unreachable: ${res.status}`);
  return res.json();
}

// ── DPX flow estimate — free, no auth, full execution params ─────────────────

async function getFlowEstimate(amountUsd, fromCurrency, toCurrency, recipientAddress, env) {
  const params = new URLSearchParams({
    amount:    String(amountUsd),
    from:      fromCurrency || 'USD',
    to:        toCurrency   || 'USD',
    recipient: recipientAddress || '0x0000000000000000000000000000000000000000',
  });
  const res = await fetch(`${env.DPX_AGENT_URL}/flow-estimate?${params}`, {
    headers: { 'User-Agent': 'DPX-Stripe-Bridge/1.0' },
    signal:  AbortSignal.timeout(10_000),
  });
  if (!res.ok) throw new Error(`flow-estimate: ${res.status}`);
  return res.json();
}

// ── KV audit log ──────────────────────────────────────────────────────────────

async function logEvent(eventId, payload, env) {
  if (!env.STRIPE_EVENTS) return; // KV not yet configured — skip silently
  const key = `stripe:event:${eventId}`;
  await env.STRIPE_EVENTS.put(key, JSON.stringify({
    ...payload,
    loggedAt: new Date().toISOString(),
  }), { expirationTtl: 30 * 24 * 60 * 60 }); // 30-day retention
}

// ── Event handlers ────────────────────────────────────────────────────────────

async function handlePaymentSucceeded(event, env) {
  const intent  = event.data.object;
  const meta    = intent.metadata || {};

  if (meta.dpx_route !== 'true') {
    return { skipped: true, reason: 'payment_intent not flagged for DPX routing (metadata.dpx_route != "true")' };
  }

  const amountUsd          = intent.amount / 100; // Stripe: cents → USD
  const recipientAddress   = meta.counterparty_wallet;
  const targetCurrency     = meta.target_currency || 'USD';

  // 1. Oracle check
  let oracle;
  try {
    oracle = await checkOracle(env);
  } catch (e) {
    // Log and return queued — don't drop the settlement on oracle timeout
    const result = { status: 'queued_oracle_unreachable', stripeIntentId: intent.id, amountUsd };
    await logEvent(event.id, { event: 'payment_intent.succeeded', result }, env);
    return result;
  }

  if (oracle.status === 'UNSTABLE') {
    const result = { status: 'queued_oracle_unstable', stripeIntentId: intent.id, amountUsd, oracle };
    await logEvent(event.id, { event: 'payment_intent.succeeded', result }, env);
    return result;
  }

  // 2. Get execution params from DPX
  let estimate;
  try {
    estimate = await getFlowEstimate(amountUsd, 'USD', targetCurrency, recipientAddress, env);
  } catch (e) {
    const result = { status: 'queued_estimate_failed', stripeIntentId: intent.id, amountUsd, error: e.message };
    await logEvent(event.id, { event: 'payment_intent.succeeded', result }, env);
    return result;
  }

  // 3. Log to KV — platform picks up execution params and calls approve() + router.settle()
  const result = {
    status:         'authorized',
    stripeIntentId: intent.id,
    amountUsd,
    targetCurrency,
    recipientAddress: recipientAddress || null,
    oracle:  { status: oracle.status, score: oracle.score },
    dpx:     estimate,
    sandbox: env.SANDBOX_MODE === 'true',
    _next:   'Call approve() + router.settle() on Base mainnet using dpx.execution params.',
  };

  await logEvent(event.id, { event: 'payment_intent.succeeded', result }, env);
  return result;
}

async function handleInvoicePaid(event, env) {
  const invoice = event.data.object;
  const meta    = invoice.metadata || {};

  if (meta.dpx_route !== 'true') {
    return { skipped: true, reason: 'invoice not flagged for DPX routing' };
  }

  const amountUsd        = invoice.amount_paid / 100;
  const recipientAddress = meta.counterparty_wallet;
  const targetCurrency   = meta.target_currency || 'USD';

  let oracle;
  try {
    oracle = await checkOracle(env);
  } catch {
    const result = { status: 'queued_oracle_unreachable', invoiceId: invoice.id, amountUsd };
    await logEvent(event.id, { event: 'invoice.paid', result }, env);
    return result;
  }

  let estimate;
  try {
    estimate = await getFlowEstimate(amountUsd, 'USD', targetCurrency, recipientAddress, env);
  } catch (e) {
    const result = { status: 'queued_estimate_failed', invoiceId: invoice.id, amountUsd, error: e.message };
    await logEvent(event.id, { event: 'invoice.paid', result }, env);
    return result;
  }

  const result = {
    status:         'authorized',
    invoiceId:      invoice.id,
    amountUsd,
    targetCurrency,
    recipientAddress: recipientAddress || null,
    oracle:  { status: oracle.status, score: oracle.score },
    dpx:     estimate,
    sandbox: env.SANDBOX_MODE === 'true',
    _next:   'Call approve() + router.settle() on Base mainnet using dpx.execution params.',
  };

  await logEvent(event.id, { event: 'invoice.paid', result }, env);
  return result;
}

// ── Main handler ──────────────────────────────────────────────────────────────

export default {
  async fetch(request, env) {
    const url    = new URL(request.url);
    const method = request.method;

    // Health check — no auth required
    if (method === 'GET' && url.pathname === '/health') {
      return new Response(JSON.stringify({ status: 'ok', worker: 'dpx-stripe-webhook' }), {
        headers: { 'Content-Type': 'application/json' },
      });
    }

    // Event log lookup — GET /events/:stripeEventId
    const evtMatch = url.pathname.match(/^\/events\/(.+)$/);
    if (method === 'GET' && evtMatch && env.STRIPE_EVENTS) {
      const val = await env.STRIPE_EVENTS.get(`stripe:event:${evtMatch[1]}`, 'json');
      if (!val) return new Response(JSON.stringify({ error: 'not found' }), { status: 404, headers: { 'Content-Type': 'application/json' } });
      return new Response(JSON.stringify(val), { headers: { 'Content-Type': 'application/json' } });
    }

    if (method !== 'POST') {
      return new Response('Method not allowed', { status: 405 });
    }

    const body      = await request.text();
    const sigHeader = request.headers.get('stripe-signature');

    // Verify Stripe signature
    if (!env.STRIPE_WEBHOOK_SECRET) {
      return new Response(JSON.stringify({ error: 'STRIPE_WEBHOOK_SECRET not configured' }), {
        status: 500, headers: { 'Content-Type': 'application/json' },
      });
    }

    try {
      await verifyStripeSignature(body, sigHeader, env.STRIPE_WEBHOOK_SECRET);
    } catch (e) {
      return new Response(JSON.stringify({ error: e.message }), {
        status: 400, headers: { 'Content-Type': 'application/json' },
      });
    }

    let event;
    try {
      event = JSON.parse(body);
    } catch {
      return new Response(JSON.stringify({ error: 'Invalid JSON body' }), {
        status: 400, headers: { 'Content-Type': 'application/json' },
      });
    }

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

    // Always return 200 — Stripe retries on non-2xx
    return new Response(JSON.stringify(result), {
      status: 200,
      headers: { 'Content-Type': 'application/json' },
    });
  },
};
