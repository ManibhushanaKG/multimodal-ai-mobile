"""YOLO object detection shared by the web UI, API, and live assistant."""

from __future__ import annotations

from pathlib import Path
from threading import Lock
from typing import Any

import torch
from ultralytics import YOLO

CONFIDENCE_THRESHOLD = 0.65
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
_model: YOLO | None = None
_model_lock = Lock()


def get_model() -> YOLO:
    """Load the local YOLO weights once, on the available accelerator."""
    global _model
    if _model is None:
        with _model_lock:
            if _model is None:
                weights = Path(__file__).resolve().parents[1] / "yolo11s.pt"
                if not weights.exists():
                    raise FileNotFoundError(f"YOLO weights were not found: {weights}")
                _model = YOLO(str(weights))
                _model.to(DEVICE)
    return _model


def _position(center_x: float, frame_width: int) -> str:
    ratio = center_x / max(frame_width, 1)
    if ratio < 0.2:
        return "far left"
    if ratio < 0.4:
        return "left"
    if ratio <= 0.6:
        return "center"
    if ratio <= 0.8:
        return "right"
    return "far right"


def _distance(area_ratio: float) -> str:
    if area_ratio >= 0.30:
        return "very close"
    if area_ratio >= 0.12:
        return "close"
    if area_ratio >= 0.035:
        return "medium distance"
    return "far"


def detect_objects(frame: Any, confidence: float = CONFIDENCE_THRESHOLD):
    """Return labels, raw Ultralytics results, and JSON-ready object records."""
    model = get_model()
    results = model(frame, conf=confidence, verbose=False, device=DEVICE)
    frame_height, frame_width = frame.shape[:2]
    frame_area = max(frame_height * frame_width, 1)
    objects: list[dict[str, Any]] = []
    for result in results:
        for box in result.boxes:
            score = float(box.conf[0])
            if score < confidence:
                continue
            x1, y1, x2, y2 = (float(value) for value in box.xyxy[0].tolist())
            width, height = max(0.0, x2 - x1), max(0.0, y2 - y1)
            area = width * height
            label = str(model.names[int(box.cls[0])])
            objects.append({
                "label": label, "confidence": round(score, 4),
                "position": _position((x1 + x2) / 2, frame_width),
                "distance": _distance(area / frame_area), "area": round(area, 1),
                "bbox": [round(x1, 1), round(y1, 1), round(x2, 1), round(y2, 1)],
            })
    objects.sort(key=lambda item: item["confidence"], reverse=True)
    labels = list(dict.fromkeys(item["label"] for item in objects))
    return labels, results, objects
