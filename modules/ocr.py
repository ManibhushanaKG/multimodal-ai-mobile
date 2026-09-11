"""OCR preprocessing and reading-order cleanup shared across clients."""

from __future__ import annotations

from threading import Lock

import cv2
import easyocr
import numpy as np
import torch
from PIL import Image

MIN_CONFIDENCE = 0.40
_reader = None
_reader_lock = Lock()


def get_reader():
    global _reader
    if _reader is None:
        with _reader_lock:
            if _reader is None:
                _reader = easyocr.Reader(["en"], gpu=torch.cuda.is_available())
    return _reader


def _as_bgr(source: str | Image.Image | np.ndarray) -> np.ndarray | None:
    if isinstance(source, np.ndarray):
        return source.copy()
    if isinstance(source, Image.Image):
        return cv2.cvtColor(np.array(source.convert("RGB")), cv2.COLOR_RGB2BGR)
    return cv2.imread(source)


def extract_text(source: str | Image.Image | np.ndarray, min_confidence: float = MIN_CONFIDENCE) -> str:
    """Read rotated English text, filter duplicates, and preserve reading order."""
    image = _as_bgr(source)
    if image is None:
        return ""
    image = cv2.resize(image, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    gray = cv2.equalizeHist(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY))
    gray = cv2.GaussianBlur(gray, (3, 3), 0)
    results = get_reader().readtext(gray, detail=1, paragraph=False, rotation_info=[90, 180, 270])
    lines, seen = [], set()
    for box, text, score in results:
        clean = " ".join(str(text).split())
        key = clean.casefold()
        if not clean or float(score) < min_confidence or key in seen:
            continue
        seen.add(key)
        lines.append((min(point[1] for point in box), min(point[0] for point in box), clean))
    lines.sort(key=lambda line: (round(line[0] / 40), line[1]))
    return " ".join(line[2] for line in lines)
