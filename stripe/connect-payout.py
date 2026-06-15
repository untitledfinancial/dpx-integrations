"""
DPX + Stripe Connect — international marketplace payout bridge

Use case: a marketplace platform (SaaS, freight, professional services)
collects payments from buyers via Stripe, then disburses to international
suppliers via DPX cross-border settlement instead of Stripe Connect payouts
(which don't reach non-Stripe countries and charge 0.25% + $2 per payout).

Flow:
  Buyer pays → Stripe Collect → Platform account
  Platform triggers → DPX settlement → Supplier wallet (EUR/GBP/etc.)

Install:
  pip install stripe requests

Usage:
  python connect-payout.py
"""

import stripe
import requests
import os
from datetime import datetime

stripe.api_key = os.environ["STRIPE_SECRET_KEY"]
DPX_API       = "https://api.untitledfinancial.com"
DPX_STABILITY = "https://stability.untitledfinancial.com"
DPX_API_KEY   = os.environ.get("DPX_API_KEY", "")


def get_oracle_status() -> dict:
    return requests.get(f"{DPX_STABILITY}/reliability", timeout=10).json()


def get_dpx_quote(amount_usd: float, has_fx: bool, esg_score: float = 75) -> dict:
    return requests.get(f"{DPX_STABILITY}/quote", timeout=10, params={
        "amountUsd": amount_usd,
        "hasFx": str(has_fx).lower(),
        "esgScore": esg_score,
    }).json()


def process_marketplace_payout(
    stripe_charge_id: str,
    supplier_wallet: str,
    target_currency: str = "EUR",
    supplier_esg_score: float = 75,
) -> dict:
    """
    Given a completed Stripe charge, route the net disbursement to a supplier via DPX.

    Args:
        stripe_charge_id:   Stripe charge ID (ch_...) that has already succeeded
        supplier_wallet:    Supplier's Ethereum wallet address for DPX settlement
        target_currency:    Currency the supplier receives (EUR, GBP, etc.)
        supplier_esg_score: Supplier ESG score from your compliance records

    Returns:
        dict with oracle status, quote, and settlement reference
    """

    # 1. Retrieve the Stripe charge to get net amount
    charge = stripe.Charge.retrieve(stripe_charge_id)
    if charge.status != "succeeded":
        return {"error": f"Charge {stripe_charge_id} is not succeeded: {charge.status}"}

    gross_usd   = charge.amount / 100
    stripe_fee  = charge.application_fee_amount / 100 if charge.application_fee_amount else 0
    platform_cut = gross_usd * 0.05  # example: platform takes 5%
    disbursement_usd = gross_usd - stripe_fee - platform_cut

    print(f"Stripe charge: ${gross_usd:.2f}")
    print(f"Stripe fee:    ${stripe_fee:.2f}")
    print(f"Platform cut:  ${platform_cut:.2f}")
    print(f"Disbursement:  ${disbursement_usd:.2f} → DPX → {target_currency}")

    # 2. Oracle pre-check
    oracle = get_oracle_status()
    print(f"\nDPX oracle: {oracle.get('status')} (score {oracle.get('score')})")
    if oracle.get("status") == "UNSTABLE":
        return {
            "error": "DPX oracle UNSTABLE — hold disbursement and retry",
            "oracle": oracle
        }

    # 3. Get DPX settlement quote
    has_fx = target_currency != "USD"
    quote  = get_dpx_quote(disbursement_usd, has_fx, supplier_esg_score)
    print(f"\nDPX quote:")
    print(f"  All-in fee:  {quote.get('totalFeePercent')}%")
    print(f"  Net to supplier: ${quote.get('netAmount'):.2f} (≈ {target_currency} equivalent)")
    print(f"  Quote expires: {quote.get('expiresAt')}")

    # 4. In production: call DPX settlement.execute here
    # This requires DPX_API_KEY and executor wallet funded with USDC
    # settlement = requests.post(f"{DPX_API}/settlement/execute", json={
    #     "amount": disbursement_usd,
    #     "recipientWallet": supplier_wallet,
    #     "targetCurrency": target_currency,
    #     "quoteId": quote["quoteId"],
    # }, headers={"DPX-API-Key": DPX_API_KEY}).json()

    return {
        "stripeChargeId": stripe_charge_id,
        "grossUsd": gross_usd,
        "disbursementUsd": disbursement_usd,
        "supplierWallet": supplier_wallet,
        "targetCurrency": target_currency,
        "oracleStatus": oracle.get("status"),
        "quote": quote,
        "processedAt": datetime.utcnow().isoformat(),
        "note": "Ready for settlement.execute — fund executor wallet with USDC to activate"
    }


if __name__ == "__main__":
    # Example — replace with a real charge ID from your Stripe dashboard
    result = process_marketplace_payout(
        stripe_charge_id="ch_example_replace_me",
        supplier_wallet="0xSupplierWalletAddress",
        target_currency="EUR",
        supplier_esg_score=82,
    )
    import json
    print("\n── Result ──")
    print(json.dumps(result, indent=2))
