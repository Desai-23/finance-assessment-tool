from fastapi import APIRouter, UploadFile, File, HTTPException
import pandas as pd
from io import BytesIO

from app.services.metrics import to_transactions, compute_metrics

router = APIRouter(prefix="/api", tags=["analyze"])


def _get_ext(filename: str) -> str:
    filename = filename.lower().strip()
    if "." not in filename:
        return ""
    return "." + filename.split(".")[-1]


@router.post("/analyze/basic")
async def analyze_basic(file: UploadFile = File(...)):
    """
    Upload a CSV/XLSX and return:
    - normalized transactions count
    - finance metrics + finance score + risk flags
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

    try:
        tx = to_transactions(df)
        metrics = compute_metrics(tx)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {
        "filename": file.filename,
        "transactions": int(len(tx)),
        "metrics": metrics,
    }
