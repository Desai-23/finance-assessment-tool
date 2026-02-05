import os
import requests
from typing import Dict, Any

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").strip()
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "phi3").strip()  # Use phi3 since you have it

def generate_explanation(metrics: Dict[str, Any]) -> str:
    """
    Takes computed metrics JSON and returns an AI-generated explanation using Ollama.
    """
    summary = metrics.get("summary", {})
    cashflow = metrics.get("cashflow", {})
    risk_flags = metrics.get("risk_flags", [])
    cashflow_risks = cashflow.get("cashflow_risks", [])
    wc = cashflow.get("working_capital", {})
    
    prompt = f"""
You are a finance assistant for Indian SMEs.
Explain the company's financial health to a non-finance business owner in simple language.

Use this data:
- Revenue: {summary.get("revenue")}
- Expenses: {summary.get("expenses")}
- Net: {summary.get("net")}
- Profit Margin: {summary.get("profit_margin")}
- Finance Score (0-100): {summary.get("finance_score")}

Working capital / cashflow:
- Avg Monthly Inflow: {wc.get("avg_monthly_inflow")}
- Avg Monthly Outflow: {wc.get("avg_monthly_outflow")}
- Net Monthly Cashflow: {wc.get("net_monthly_cashflow")}
- Cash Buffer (Months): {wc.get("cash_buffer_months_estimate")}

Risk flags:
- Basic Risks: {risk_flags}
- Cashflow Risks: {cashflow_risks}

Output format:
1) 2-3 sentence summary
2) Why the Finance Score is what it is (3 bullet points)
3) Cashflow & Working Capital insight (2 bullet points)
4) Actionable recommendations (5 bullets max)

Keep it concise and practical. No jargon.
"""
    
    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt.strip(),  # Changed from "messages" to "prompt"
        "stream": False,
        "options": {"temperature": 0.4},
    }
    
    try:
        # Use /api/generate endpoint instead of /api/chat
        r = requests.post(f"{OLLAMA_BASE_URL}/api/generate", json=payload, timeout=120)
        r.raise_for_status()
        data = r.json()
        return data["response"]  # Changed from data["message"]["content"]
    except Exception as e:
        return f"[Ollama error] {str(e)}"
    