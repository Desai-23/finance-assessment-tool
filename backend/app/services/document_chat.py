import re

from typing import List, Dict, Any, Tuple, Optional

import pandas as pd

from app.services.ollama_client import OLLAMA_BASE_URL, OLLAMA_MODEL
import requests


def df_to_document_text(df: pd.DataFrame, max_rows: int = 60) -> str:
    """
    Converts the uploaded CSV/XLSX into a readable text document for retrieval + LLM context.
    We keep it compact: column list + a sample of rows.
    """
    cols = [str(c) for c in df.columns.tolist()]
    head = df.head(max_rows).copy()

    lines = []
    lines.append("DOCUMENT TYPE: tabular export (CSV/XLSX)")
    lines.append(f"COLUMNS ({len(cols)}): " + ", ".join(cols))
    lines.append("")
    lines.append("SAMPLE ROWS:")
    for i, row in head.iterrows():
        # show row as key=value pairs (short)
        items = []
        for c in cols:
            v = row.get(c, "")
            v = "" if pd.isna(v) else str(v)
            if len(v) > 80:
                v = v[:80] + "..."
            items.append(f"{c}={v}")
        lines.append(f"- Row {int(i)}: " + "; ".join(items))
    return "\n".join(lines)


def chunk_text(text: str, chunk_size: int = 900, overlap: int = 150) -> List[str]:
    """
    Simple character-based chunking with overlap.
    """
    text = text.strip()
    if not text:
        return []
    chunks = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + chunk_size, n)
        chunks.append(text[start:end])
        if end == n:
            break
        start = max(0, end - overlap)
    return chunks


def tokenize(s: str) -> List[str]:
    s = s.lower()
    s = re.sub(r"[^a-z0-9\s]", " ", s)
    toks = [t for t in s.split() if len(t) > 2]
    return toks


def score_chunk(query: str, chunk: str) -> int:
    """
    Keyword overlap scoring: counts how many query tokens appear in the chunk.
    """
    q = set(tokenize(query))
    c = set(tokenize(chunk))
    return sum(1 for t in q if t in c)


def retrieve_top_chunks(query: str, chunks: List[str], k: int = 4) -> List[Tuple[int, str, int]]:
    scored = []
    for idx, ch in enumerate(chunks):
        s = score_chunk(query, ch)
        if s > 0:
            scored.append((idx, ch, s))
    scored.sort(key=lambda x: x[2], reverse=True)
    return scored[:k]


def ollama_answer_with_context(
    question: str,
    metrics: Dict[str, Any],
    chunks_with_scores: List[Tuple[int, str, int]],
    chat_history: Optional[List[Dict[str, str]]] = None,
) -> Dict[str, Any]:
    """
    Calls Ollama with:
    - metrics summary
    - retrieved document chunks
    - user question
    Returns: answer + citations metadata
    """
    summary = metrics.get("summary", {})
    cashflow = metrics.get("cashflow", {})
    wc = cashflow.get("working_capital", {})
    risk_flags = metrics.get("risk_flags", [])
    cashflow_risks = cashflow.get("cashflow_risks", [])

    citations = [
        {"chunk_id": idx, "score": score, "text_preview": ch[:220] + ("..." if len(ch) > 220 else "")}
        for (idx, ch, score) in chunks_with_scores
    ]

    context_blocks = []
    for (idx, ch, score) in chunks_with_scores:
        context_blocks.append(f"[CHUNK {idx} | score={score}]\n{ch}")

    context_text = "\n\n".join(context_blocks) if context_blocks else "No relevant chunks found."

    system = (
        "You are a finance assistant for SMEs. "
        "Answer using only the provided document chunks and computed metrics. "
        "If the answer is not present, say 'Not found in the uploaded document' and suggest what data is needed. "
        "Be concise and practical."
    )

    user_prompt = f"""
You have:
1) COMPUTED METRICS (trusted):
- Finance Score: {summary.get("finance_score")}
- Revenue: {summary.get("revenue")}
- Expenses: {summary.get("expenses")}
- Net: {summary.get("net")}
- Profit Margin: {summary.get("profit_margin")}
Working capital:
- Avg Monthly Inflow: {wc.get("avg_monthly_inflow")}
- Avg Monthly Outflow: {wc.get("avg_monthly_outflow")}
- Net Monthly Cashflow: {wc.get("net_monthly_cashflow")}
- Cash Buffer (Months): {wc.get("cash_buffer_months_estimate")}
Risk flags:
- Basic: {risk_flags}
- Cashflow: {cashflow_risks}

2) DOCUMENT CHUNKS (evidence):
{context_text}

TASK:
Answer the user question:
"{question}"

Rules:
- If you use evidence, mention the chunk id like: (source: CHUNK 2)
- If not found, say so clearly.
- Provide 2-5 bullet recommendations if applicable.
""".strip()

    messages = [{"role": "system", "content": system}]
    if chat_history:
        # keep short history only (avoid huge context)
        messages.extend(chat_history[-6:])
    messages.append({"role": "user", "content": user_prompt})

    payload = {
        "model": OLLAMA_MODEL,
        "messages": messages,
        "stream": False,
        "options": {"temperature": 0.3},
    }

    r = requests.post(f"{OLLAMA_BASE_URL}/api/chat", json=payload, timeout=120)
    r.raise_for_status()
    data = r.json()
    answer = data["message"]["content"]

    return {"answer": answer, "citations": citations}



