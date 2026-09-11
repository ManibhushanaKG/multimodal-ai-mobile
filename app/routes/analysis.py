from fastapi import APIRouter, File, HTTPException, Query, UploadFile

from app.models.schemas import AnalysisResponse
from app.services.analysis import InvalidImageError, get_analysis_service

router = APIRouter(tags=["analysis"])
MAX_UPLOAD_BYTES = 12 * 1024 * 1024


@router.post("/analyze", response_model=AnalysisResponse)
async def analyze_image(image: UploadFile = File(...), confidence: float = Query(0.65, ge=0.05, le=0.95)) -> AnalysisResponse:
    if image.content_type not in {"image/jpeg", "image/jpg", "image/png", "image/webp"}:
        raise HTTPException(status_code=415, detail="Use a JPEG, PNG, or WEBP image.")
    payload = await image.read(MAX_UPLOAD_BYTES + 1)
    if len(payload) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Image must be 12 MB or smaller.")
    try:
        return get_analysis_service().analyze_bytes(payload, confidence)
    except InvalidImageError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
