from fastapi import APIRouter, UploadFile, File, HTTPException
import pandas as pd
from io import BytesIO

router = APIRouter(prefix="/api", tags=["upload"])

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}


def _get_ext(filename: str) -> str:
    filename = filename.lower().strip()
    if "." not in filename:
        return ""
    return "." + filename.split(".")[-1]


@router.post("/upload/preview")
async def upload_preview(file: UploadFile = File(...)):
    """
    Upload a CSV/XLSX and return:
    - filename
    - detected columns
    - first 20 rows as JSON
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Missing filename")

    ext = _get_ext(file.filename)
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Upload CSV or XLSX.",
        )

    content = await file.read()

    try:
        if ext == ".csv":
            # Try UTF-8; if it fails, try latin-1 fallback
            try:
                df = pd.read_csv(BytesIO(content))
            except UnicodeDecodeError:
                df = pd.read_csv(BytesIO(content), encoding="latin-1")
        else:
            df = pd.read_excel(BytesIO(content))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {str(e)}")

    # Basic clean
    df.columns = [str(c).strip() for c in df.columns]

    preview_df = df.head(20).copy()

    return {
        "filename": file.filename,
        "rows": len(df),
        "columns": list(df.columns),
        "preview": preview_df.fillna("").to_dict(orient="records"),
    }

