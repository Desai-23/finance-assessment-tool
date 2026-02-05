from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers.finance_code import router as finance_router
from app.routers.upload import router as upload_router
from app.routers.analyze import router as analyze_router
from app.routers.explain import router as explain_router
from app.routers.chat import router as chat_router




app = FastAPI(title=settings.app_name)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)






app.include_router(finance_router)
app.include_router(upload_router)
app.include_router(analyze_router)
app.include_router(explain_router)
app.include_router(chat_router)





@app.get("/")
def root():
    return {"message": "Finance Assessment Tool backend is running"}

