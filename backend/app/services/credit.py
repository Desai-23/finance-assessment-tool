from dataclasses import dataclass
from typing import Dict, Any, List


@dataclass
class CreditResult:
    readiness: str
    score: int
    reasons: List[str]
    recommended_products: List[Dict[str, Any]]


def _clamp(v: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, v))


def compute_credit_readiness(metrics: Dict[str, Any]) -> Dict[str, Any]:
    """
    Rule-based credit readiness (hackathon-friendly, explainable).
    Uses your computed metrics: finance_score, profit_margin, net, cash buffer, risk flags.
    """
    summary = metrics.get("summary", {}) or {}
    cashflow = metrics.get("cashflow", {}) or {}
    wc = cashflow.get("working_capital", {}) or {}

    finance_score = float(summary.get("finance_score", 0) or 0)
    profit_margin = float(summary.get("profit_margin", 0) or 0)  # fraction
    net = float(summary.get("net", 0) or 0)

    cash_buffer = float(wc.get("cash_buffer_months_estimate", 0) or 0)
    net_monthly_cf = float(wc.get("net_monthly_cashflow", 0) or 0)

    risk_flags = metrics.get("risk_flags", []) or []
    cashflow_risks = cashflow.get("cashflow_risks", []) or []

    # ---- Score components (0..100) ----
    # 1) Existing Finance Score contributes strongly (0..60)
    base = _clamp(finance_score, 0, 100) * 0.60

    # 2) Profitability (0..20)
    # >= 20% margin => full points
    prof_points = _clamp((profit_margin / 0.20) * 20, 0, 20)

    # 3) Liquidity (0..15)
    # >= 3 months buffer => full points
    liq_points = _clamp((cash_buffer / 3.0) * 15, 0, 15)

    # 4) Penalties (0..15)
    penalties = 0
    if net <= 0:
        penalties += 10
    if net_monthly_cf <= 0:
        penalties += 8
    if cash_buffer < 1:
        penalties += 5
    penalties += min(8, 2 * (len(risk_flags) + len(cashflow_risks)))

    raw_score = base + prof_points + liq_points - penalties
    credit_score = int(round(_clamp(raw_score, 0, 100)))

    # ---- Readiness band ----
    if credit_score >= 75:
        readiness = "Strong"
    elif credit_score >= 55:
        readiness = "Moderate"
    else:
        readiness = "Weak"

    # ---- Reasons (explainable) ----
    reasons = []
    reasons.append(f"Credit score derived from Finance Score ({int(finance_score)}/100), profitability, and liquidity.")
    if net > 0:
        reasons.append(f"Business is profitable (Net = {net:.2f}).")
    else:
        reasons.append(f"Business is not profitable yet (Net = {net:.2f}).")

    reasons.append(f"Profit margin is {profit_margin*100:.1f}% (higher is better).")
    reasons.append(f"Estimated cash buffer is {cash_buffer:.2f} months of expenses.")

    if risk_flags:
        reasons.append(f"Basic risk flags: {', '.join(risk_flags[:4])}{'...' if len(risk_flags) > 4 else ''}")
    if cashflow_risks:
        reasons.append(f"Cashflow risks: {', '.join(cashflow_risks[:4])}{'...' if len(cashflow_risks) > 4 else ''}")

    # ---- Product recommendations ----
    products = recommend_loan_products(
        credit_score=credit_score,
        profit_margin=profit_margin,
        cash_buffer=cash_buffer,
        net_monthly_cf=net_monthly_cf,
    )

    return {
        "credit_score": credit_score,
        "credit_readiness": readiness,
        "reasons": reasons,
        "recommended_products": products,
    }


def recommend_loan_products(
    credit_score: int,
    profit_margin: float,
    cash_buffer: float,
    net_monthly_cf: float,
) -> List[Dict[str, Any]]:
    """
    Simple, explainable mapping to product types.
    Not bank-specific; judge-friendly.
    """
    recs: List[Dict[str, Any]] = []

    # If liquidity is weak => focus on working capital tools
    if cash_buffer < 1.0 or net_monthly_cf < 0:
        recs.append({
            "product": "Working Capital Loan (Short-term)",
            "why": "Helps manage day-to-day expenses when cash buffer is low or cashflow is negative.",
            "typical_use": "Inventory, salaries, vendor payments, operational expenses",
            "risk_note": "Avoid over-borrowing; pair with cost controls and collections improvement."
        })
        recs.append({
            "product": "Invoice Financing / Receivables Discounting",
            "why": "Turns pending customer invoices into immediate cash to reduce cashflow gaps.",
            "typical_use": "Businesses with credit sales and delayed collections",
            "risk_note": "Works best if invoices and customer payment behavior are reliable."
        })

    # If credit score is strong => lower-cost flexible products
    if credit_score >= 75 and cash_buffer >= 1.0 and net_monthly_cf >= 0:
        recs.append({
            "product": "Overdraft / Cash Credit Limit",
            "why": "Flexible credit line for short-term needs with interest only on used amount.",
            "typical_use": "Seasonal sales, short gaps in cashflow, emergency liquidity",
            "risk_note": "Keep utilization disciplined to avoid interest build-up."
        })

    # If profitable and decent readiness => term loan can make sense
    if profit_margin >= 0.10 and credit_score >= 55:
        recs.append({
            "product": "Term Loan (Growth / Expansion)",
            "why": "Suitable when profitability is stable and you can repay via monthly cashflow.",
            "typical_use": "Capex, expansion, equipment purchase, hiring",
            "risk_note": "Ensure EMI fits net monthly cashflow."
        })

    # If weak readiness => suggest safer alternatives
    if credit_score < 55:
        recs.append({
            "product": "Merchant Cash Advance / Revenue-based Financing (Alternative)",
            "why": "Option for early-stage businesses with weaker credit but consistent sales.",
            "typical_use": "Short-term working capital when banks/NBFCs are strict",
            "risk_note": "Often higher cost; use cautiously."
        })

    # If none added (edge case), add a generic suggestion
    if not recs:
        recs.append({
            "product": "Working Capital Line / OD",
            "why": "General liquidity tool; selection depends on your cashflow pattern.",
            "typical_use": "Operating expenses and seasonal needs",
            "risk_note": "Review repayment ability and interest rates."
        })

    return recs
