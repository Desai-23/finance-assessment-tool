from fastapi import APIRouter, UploadFile, File, Form, HTTPException
import pandas as pd
from io import BytesIO
import json

from app.services.metrics import to_transactions, compute_metrics
from app.services.document_chat import (
    df_to_document_text,
    chunk_text,
    retrieve_top_chunks,
    ollama_answer_with_context,
)

router = APIRouter(prefix="/api", tags=["chat"])


def _get_ext(filename: str) -> str:
    filename = filename.lower().strip()
    if "." not in filename:
        return ""
    return "." + filename.split(".")[-1]


@router.post("/chat")
async def chat_with_document(
    file: UploadFile = File(...),
    question: str = Form(...),
    history_json: str = Form("[]"),
):
    """
    Upload CSV/XLSX + question -> retrieve relevant chunks -> Ollama answer.
    history_json is optional and should be a JSON list of chat messages:
    [{"role":"user","content":"..."}, {"role":"assistant","content":"..."}]
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename")

    ext = _get_ext(file.filename)
    if ext not in {".csv", ".xlsx", ".xls"}:
        raise HTTPException(status_code=400, detail="Upload CSV or XLSX")

    content = await file.read()

    try:
        if ext == ".csv":
            try:
                df = pd.read_csv(BytesIO(content))
            except UnicodeDecodeError:
                df = pd.read_csv(BytesIO(content), encoding="latin-1")
        else:
            df = pd.read_excel(BytesIO(content))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {str(e)}")

    # Parse chat history safely
    try:
        history = json.loads(history_json) if history_json else []
        if not isinstance(history, list):
            history = []
    except Exception:
        history = []

    # Compute metrics from transactions (your existing pipeline)
    try:
        tx = to_transactions(df)
        metrics = compute_metrics(tx)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Build "document text" and retrieve relevant chunks
    doc_text = df_to_document_text(df)
    chunks = chunk_text(doc_text, chunk_size=900, overlap=150)
    top = retrieve_top_chunks(question, chunks, k=4)

    result = ollama_answer_with_context(
        question=question,
        metrics=metrics,
        chunks_with_scores=top,
        chat_history=history,
    )

    return {
        "filename": file.filename,
        "question": question,
        "answer": result["answer"],
        "citations": result["citations"],
    }
