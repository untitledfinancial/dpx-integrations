#!/usr/bin/env bash
# DPX Protocol — cURL Reference Examples
# All B2B settlement and intelligence endpoints
#
# Usage: DPX_API_KEY=your_key bash dpx-examples.sh
#
# Replace placeholder values marked with <ANGLE_BRACKETS> before running.

set -euo pipefail

DPX_API_KEY="${DPX_API_KEY:-your_api_key_here}"
COUNTERPARTY_WALLET="${COUNTERPARTY_WALLET:-0xCounterpartyWalletAddress}"
SENDER_WALLET="${SENDER_WALLET:-0xYourSenderWalletAddress}"

echo "═══════════════════════════════════════════════════"
echo "  DPX Protocol — cURL Examples"
echo "═══════════════════════════════════════════════════"

# ── 1. Pre-settlement oracle (FREE — no API key required) ─────────────────────

echo ""
echo "1. Oracle stability check (free)"
curl -s -H "Accept: application/json" \
  "https://stability.untitledfinancial.com/reliability" | jq .

# ── 2. Rail health ────────────────────────────────────────────────────────────

echo ""
echo "2. Rail health — USD-EUR corridor"
curl -s \
  -H "Accept: application/json" \
  -H "X-DPX-API-Key: $DPX_API_KEY" \
  "https://stability.untitledfinancial.com/rail-status?corridor=USD-EUR" | jq .

# ── 3. FX intelligence ────────────────────────────────────────────────────────

echo ""
echo "3. FX settlement conditions"
curl -s \
  -H "Accept: application/json" \
  -H "X-DPX-API-Key: $DPX_API_KEY" \
  "https://stability.untitledfinancial.com/fx-intelligence" | jq .

# ── 4. ESG counterparty score ─────────────────────────────────────────────────

echo ""
echo "4. ESG score for counterparty $COUNTERPARTY_WALLET"
curl -s \
  -H "Accept: application/json" \
  -H "X-DPX-API-Key: $DPX_API_KEY" \
  "https://esg.untitledfinancial.com/esg-score?address=$COUNTERPARTY_WALLET" | jq .

# ── 5. SFDR dashboard ─────────────────────────────────────────────────────────

echo ""
echo "5. SFDR PAI dashboard"
curl -s \
  -H "Accept: application/json" \
  -H "X-DPX-API-Key: $DPX_API_KEY" \
  "https://intelligence.untitledfinancial.com/v1/intelligence/sfdr-dashboard?address=$COUNTERPARTY_WALLET" | jq .

# ── 6. AML compliance screen ──────────────────────────────────────────────────

echo ""
echo "6. Compliance / AML screen"
curl -s \
  -H "Accept: application/json" \
  -H "X-DPX-API-Key: $DPX_API_KEY" \
  "https://compliance.untitledfinancial.com/screen?address=$COUNTERPARTY_WALLET" | jq .

# ── 7. Settlement quote ───────────────────────────────────────────────────────

echo ""
echo "7. Settlement quote — \$250,000 USD → EUR"
QUOTE=$(curl -s \
  -X POST \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -H "X-DPX-API-Key: $DPX_API_KEY" \
  -d '{
    "amountUsd": 250000,
    "destinationCurrency": "EUR",
    "counterpartyWallet": "'"$COUNTERPARTY_WALLET"'"
  }' \
  "https://api.untitledfinancial.com/v1/settlement/quote")

echo "$QUOTE" | jq .
QUOTE_ID=$(echo "$QUOTE" | jq -r '.quoteId')
echo "Quote ID: $QUOTE_ID"

# ── 8. Execute settlement ─────────────────────────────────────────────────────

echo ""
echo "8. Execute settlement (uses quoteId from step 7)"
# NOTE: Only run this when ready to execute a real settlement.
# Remove the 'echo' prefix to actually call the endpoint.
echo "[DRY RUN — remove echo to execute]"
echo curl -s \
  -X POST \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -H "X-DPX-API-Key: $DPX_API_KEY" \
  -d "{
    \"quoteId\": \"$QUOTE_ID\",
    \"senderWallet\": \"$SENDER_WALLET\",
    \"recipientWallet\": \"$COUNTERPARTY_WALLET\",
    \"reference\": \"INV-2026-001\"
  }" \
  "https://api.untitledfinancial.com/v1/settlement/execute"

# ── 9. Poll settlement status ─────────────────────────────────────────────────

echo ""
echo "9. Poll settlement status"
echo "[Replace SETTLEMENT_ID with actual ID from execute response]"
SETTLEMENT_ID="${SETTLEMENT_ID:-<settlement_id_from_execute>"
curl -s \
  -H "Accept: application/json" \
  -H "X-DPX-API-Key: $DPX_API_KEY" \
  "https://api.untitledfinancial.com/v1/settlement/status?id=$SETTLEMENT_ID" | jq . || true

# ── 10. Integration verification ──────────────────────────────────────────────

echo ""
echo "10. Start integration verification (first-time setup)"
VERIFY=$(curl -s \
  -X POST \
  -H "Accept: application/json" \
  -H "Content-Type: application/json" \
  -H "X-DPX-API-Key: $DPX_API_KEY" \
  -d "{\"walletAddress\": \"$SENDER_WALLET\"}" \
  "https://api.untitledfinancial.com/integration/verify")

echo "$VERIFY" | jq .
VERIFICATION_ID=$(echo "$VERIFY" | jq -r '.verificationId')
echo "Send 0.01 USDC to deposit address, then check status:"
echo "curl -s -H 'X-DPX-API-Key: \$DPX_API_KEY' 'https://api.untitledfinancial.com/integration/status?id=$VERIFICATION_ID' | jq ."

# ── 11. Intelligence endpoints ────────────────────────────────────────────────

echo ""
echo "11. Intelligence — Cascade Risk"
curl -s \
  -H "Accept: application/json" \
  -H "X-DPX-API-Key: $DPX_API_KEY" \
  "https://intelligence.untitledfinancial.com/v1/intelligence/cascade" | jq .

echo ""
echo "12. Intelligence — Shipping Disruption"
curl -s \
  -H "Accept: application/json" \
  -H "X-DPX-API-Key: $DPX_API_KEY" \
  "https://intelligence.untitledfinancial.com/v1/intelligence/shipping-disruption" | jq .

echo ""
echo "═══════════════════════════════════════════════════"
echo "  Done. Docs: https://docs.untitledfinancial.com"
echo "═══════════════════════════════════════════════════"
