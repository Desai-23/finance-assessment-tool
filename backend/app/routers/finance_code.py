from fastapi import APIRouter

router = APIRouter(tags=["finance"])


@router.get("/health")
def health_check():
    return {"status": "ok", "service": "finance-assessment-backend"}
