"""One shared orchestration layer for Streamlit, FastAPI, and future Flutter."""

from __future__ import annotations

from io import BytesIO
from threading import Lock

import cv2
import numpy as np
from PIL import Image, UnidentifiedImageError

from app.models.schemas import AnalysisResponse
from modules.caption import generate_caption
from modules.object_detection import CONFIDENCE_THRESHOLD, detect_objects
from modules.ocr import extract_text
from modules.priority import reliable_objects
from modules.response_generator import compose_response, simplify_scene


class InvalidImageError(ValueError):
    """Raised when an uploaded payload cannot be decoded as an image."""


class AnalysisService:
    def __init__(self):
        self._inference_lock = Lock()

    @staticmethod
    def decode_image(payload: bytes) -> np.ndarray:
        try:
            with Image.open(BytesIO(payload)) as image:
                rgb = np.array(image.convert("RGB"))
        except (UnidentifiedImageError, OSError, ValueError) as error:
            raise InvalidImageError("Upload a valid JPG, JPEG, PNG, or WEBP image.") from error
        return cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

    def analyze_frame(self, frame: np.ndarray, confidence: float = CONFIDENCE_THRESHOLD) -> AnalysisResponse:
        """Run each retained model once and compose a Flutter-friendly response."""
        with self._inference_lock:
            _, _, objects = detect_objects(frame, confidence)
            caption = generate_caption(frame)
            ocr_text = extract_text(frame)
        scene = simplify_scene(caption)
        priority_objects = reliable_objects(objects)
        return AnalysisResponse(
            scene=scene,
            objects=objects,
            ocr=ocr_text,
            caption=caption,
            response=compose_response(objects, caption, ocr_text),
            priority_objects=priority_objects,
        )

    def analyze_bytes(self, payload: bytes, confidence: float = CONFIDENCE_THRESHOLD) -> AnalysisResponse:
        return self.analyze_frame(self.decode_image(payload), confidence)


_service: AnalysisService | None = None
_service_lock = Lock()


def get_analysis_service() -> AnalysisService:
    global _service
    if _service is None:
        with _service_lock:
            if _service is None:
                _service = AnalysisService()
    return _service
