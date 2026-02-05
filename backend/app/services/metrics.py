from __future__ import annotations
import pandas as pd
from typing import Dict, Any, List, Tuple
import re
from app.services.credit import compute_credit_readiness




def _safe_div(a: float, b: float) -> float:
    if b == 0:
        return 0.0
    return a / b


def _norm_col(c: str) -> str:
    return re.sub(r"\s+", " ", str(c).strip().lower())


def detect_schema(df: pd.DataFrame) -> Dict[str, str]:
    """
    Try to map arbitrary column names to standard fields:
    date, description, amount, type (credit/debit), category
    """
    cols = list(df.columns)
    norm = {_norm_col(c): c for c in cols}

    # Common possibilities
    date_candidates = ["date", "txn date", "transaction date", "posting date"]
    desc_candidates = ["description", "narration", "details", "particulars", "memo"]
    amount_candidates = ["amount", "amt", "value", "transaction amount"]
    debit_candidates = ["debit", "dr", "withdrawal", "paid out"]
    credit_candidates = ["credit", "cr", "deposit", "paid in"]
    category_candidates = ["category", "expense category", "ledger", "account head"]

    mapping = {}

    def pick(cands: List[str]) -> str | None:
        for k in cands:
            if k in norm:
                return norm[k]
        return None

    mapping["date"] = pick(date_candidates) or ""
    mapping["description"] = pick(desc_candidates) or ""
    mapping["amount"] = pick(amount_candidates) or ""
    mapping["debit"] = pick(debit_candidates) or ""
    mapping["credit"] = pick(credit_candidates) or ""
    mapping["category"] = pick(category_candidates) or ""

    # If amount is missing but debit/credit exists, we can compute amount later.
    return mapping


def to_transactions(df: pd.DataFrame) -> pd.DataFrame:
    """
    Convert a raw uploaded sheet into standardized transactions:
    columns: date, description, amount, direction, category
    direction: 'credit' (money in) or 'debit' (money out)
    amount: positive float
    """
    df = df.copy()
    df.columns = [str(c).strip() for c in df.columns]

    schema = detect_schema(df)

    # Decide how to compute amount + direction
    if schema["amount"]:
        amt_col = schema["amount"]
        # Try to infer direction using sign or a type column (not always present)
        # If amount has negatives => treat negative as debit.
        df["amount_raw"] = pd.to_numeric(df[amt_col], errors="coerce")
        df["direction"] = df["amount_raw"].apply(lambda x: "debit" if pd.notna(x) and x < 0 else "credit")
        df["amount"] = df["amount_raw"].abs()
    else:
        # Use debit/credit columns if present
        if not schema["debit"] and not schema["credit"]:
            raise ValueError("Could not detect amount/debit/credit columns in the uploaded file.")

        debit_col = schema["debit"]
        credit_col = schema["credit"]

        debit_vals = pd.to_numeric(df[debit_col], errors="coerce") if debit_col else pd.Series([None] * len(df))
        credit_vals = pd.to_numeric(df[credit_col], errors="coerce") if credit_col else pd.Series([None] * len(df))

        # if debit has value -> debit, else if credit has -> credit
        df["direction"] = ["debit" if pd.notna(d) and d != 0 else "credit" for d in debit_vals]
        df["amount"] = (debit_vals.fillna(0).abs() + credit_vals.fillna(0).abs()).astype(float)

    # Date
    if schema["date"]:
        df["date"] = pd.to_datetime(df[schema["date"]], errors="coerce")
    else:
        df["date"] = pd.NaT

    # Description
    if schema["description"]:
        df["description"] = df[schema["description"]].astype(str)
    else:
        df["description"] = ""

    # Category
    if schema["category"]:
        df["category"] = df[schema["category"]].astype(str)
    else:
        df["category"] = "Uncategorized"

    tx = df[["date", "description", "amount", "direction", "category"]].copy()
    tx = tx.dropna(subset=["amount"])
    tx = tx[tx["amount"] > 0]

    return tx


def compute_metrics(tx: pd.DataFrame) -> Dict[str, Any]:
    """
    Basic SME finance metrics + finance score + risk flags.
    """
    # Totals
    revenue = float(tx.loc[tx["direction"] == "credit", "amount"].sum())
    expenses = float(tx.loc[tx["direction"] == "debit", "amount"].sum())
    net = revenue - expenses

    # Monthly trend (if date exists)
    monthly = None
    if tx["date"].notna().any():
        tmp = tx.dropna(subset=["date"]).copy()
        tmp["month"] = tmp["date"].dt.to_period("M").astype(str)
        monthly = (
            tmp.groupby(["month", "direction"])["amount"]
            .sum()
            .unstack(fill_value=0)
            .reset_index()
            .rename(columns={"credit": "revenue", "debit": "expenses"})
        )
        if "revenue" not in monthly:
            monthly["revenue"] = 0.0
        if "expenses" not in monthly:
            monthly["expenses"] = 0.0
        monthly["net"] = monthly["revenue"] - monthly["expenses"]
        monthly_rows = monthly.to_dict(orient="records")
    else:
        monthly_rows = []

    # Top expense categories
    top_expenses = (
        tx.loc[tx["direction"] == "debit"]
        .groupby("category")["amount"]
        .sum()
        .sort_values(ascending=False)
        .head(8)
    )
    top_expenses_rows = [{"category": k, "amount": float(v)} for k, v in top_expenses.items()]

    # Simple explainable finance score (0–100)
    # Components: profitability, expense ratio, consistency
    profit_margin = (net / revenue) if revenue > 0 else (-1.0 if expenses > 0 else 0.0)
    expense_ratio = (expenses / revenue) if revenue > 0 else 1.0

    score = 50.0
    # Profitability
    score += max(min(profit_margin * 100, 25), -25)  # +/- 25 points
    # Expense discipline
    score += max(min((1 - expense_ratio) * 50, 25), -25)  # +/- 25 points

    # Consistency (if monthly exists)
    if monthly_rows:
        nets = [r.get("net", 0) for r in monthly_rows]
        pos_months = sum(1 for x in nets if x > 0)
        consistency = pos_months / max(len(nets), 1)
        score += (consistency * 20) - 10  # -10 to +10
    score = float(max(0, min(100, score)))

    # Risk flags
    flags: List[str] = []
    if revenue == 0 and expenses > 0:
        flags.append("No revenue detected but expenses exist (possible missing revenue data).")
    if profit_margin < 0:
        flags.append("Net loss detected (expenses exceed revenue).")
    if expense_ratio > 0.85 and revenue > 0:
        flags.append("High expense ratio (>85% of revenue).")
    if monthly_rows and len(monthly_rows) >= 3:
        # Check revenue declining in last 3 months
        revs = [r.get("revenue", 0) for r in monthly_rows][-3:]
        if revs[0] > revs[1] > revs[2]:
            flags.append("Revenue declining across the last 3 months.")
    cashflow = compute_cashflow_and_working_capital(tx)
    
    result = {
        "summary": {
            "revenue": revenue,
            "expenses": expenses,
            "net": net,
            "profit_margin": float(profit_margin),
            "finance_score": score,
        },
        "monthly": monthly_rows,
        "top_expenses": top_expenses_rows,
        "risk_flags": flags,
        "cashflow": cashflow
    }

    result["credit"] = compute_credit_readiness(result)

    return result 

def compute_cashflow_and_working_capital(tx: pd.DataFrame) -> dict:
    """
    Compute cashflow trends and simple working capital insights.
    """

    result = {
        "monthly_cashflow": [],
        "working_capital": {},
        "cashflow_risks": [],
    }

    if not tx["date"].notna().any():
        result["cashflow_risks"].append(
            "No transaction dates available; cashflow trend analysis skipped."
        )
        return result

    df = tx.dropna(subset=["date"]).copy()
    df["month"] = df["date"].dt.to_period("M").astype(str)

    monthly = (
        df.groupby(["month", "direction"])["amount"]
        .sum()
        .unstack(fill_value=0)
        .reset_index()
        .rename(columns={"credit": "inflow", "debit": "outflow"})
    )

    if "inflow" not in monthly:
        monthly["inflow"] = 0.0
    if "outflow" not in monthly:
        monthly["outflow"] = 0.0

    monthly["net_cashflow"] = monthly["inflow"] - monthly["outflow"]

    result["monthly_cashflow"] = monthly.to_dict(orient="records")

    # ---- Cashflow risks ----
    negative_months = monthly[monthly["net_cashflow"] < 0]
    if len(negative_months) > 0:
        result["cashflow_risks"].append(
            f"Negative cashflow detected in {len(negative_months)} month(s)."
        )

    # Volatility check
    if len(monthly) >= 3:
        volatility = monthly["net_cashflow"].std()
        avg_flow = monthly["net_cashflow"].mean()
        if abs(volatility) > abs(avg_flow) * 1.5:
            result["cashflow_risks"].append(
                "High cashflow volatility detected (unstable monthly performance)."
            )

    # ---- Working capital indicators ----
    avg_monthly_outflow = monthly["outflow"].mean()
    avg_monthly_inflow = monthly["inflow"].mean()

    cash_buffer_months = _safe_div(avg_monthly_inflow - avg_monthly_outflow, avg_monthly_outflow)

    result["working_capital"] = {
        "avg_monthly_inflow": float(avg_monthly_inflow),
        "avg_monthly_outflow": float(avg_monthly_outflow),
        "net_monthly_cashflow": float(avg_monthly_inflow - avg_monthly_outflow),
        "cash_buffer_months_estimate": round(cash_buffer_months, 2),
    }

    if cash_buffer_months < 1:
        result["cashflow_risks"].append(
            "Low cash buffer: business may struggle to cover 1 month of expenses."
        )

    return result
