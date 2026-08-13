# app/main.py

from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).parent.parent / ".env")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.database import engine, Base
from app.models import listing, image, verification, comparison, ledger_cache

from app.routers import address, ledger, listings, verification as verification_router, stats, price

Base.metadata.create_all(bind=engine)   # 테이블 생성

app = FastAPI(title="Fake Estate AI API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],   # 프론트(Vite)
    allow_methods=["*"],
    allow_headers=["*"],
)

API_PREFIX = "/api/v1"
app.include_router(address.router,             prefix=API_PREFIX)
app.include_router(ledger.router,              prefix=API_PREFIX)
app.include_router(listings.router,            prefix=API_PREFIX)
app.include_router(verification_router.router, prefix=API_PREFIX)
app.include_router(stats.router,               prefix=API_PREFIX)
app.include_router(price.router, prefix="/api/v1")

@app.get("/")
def health():
    return {"message": "Fake Estate AI server is running."}