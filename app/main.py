"""FastAPI entry point. Run with: uvicorn app.main:app --reload"""

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.routes.analysis import router as analysis_router
from app.routes.voice import router as voice_router

app = FastAPI(title="VisionAssist AI API", version="2.0.0", description="Multimodal visual-assistance API for web and Flutter clients.")
origins = [origin.strip() for origin in os.getenv("VISIONASSIST_CORS_ORIGINS", "*").split(",") if origin.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=False, allow_methods=["*"], allow_headers=["*"])
app.include_router(analysis_router)
app.include_router(voice_router)
WEB_DIR = Path(__file__).resolve().parents[1] / "web"
app.mount("/web", StaticFiles(directory=WEB_DIR), name="web")


@app.get("/", include_in_schema=False)
async def website() -> FileResponse:
    return FileResponse(WEB_DIR / "index.html")


@app.get("/health", tags=["health"])
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "visionassist-ai"}
