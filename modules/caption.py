"""Florence-2 scene captioning with one process-wide model instance."""

from __future__ import annotations

from threading import Lock
from typing import Any

import numpy as np
import torch
import cv2
from PIL import Image
from transformers import AutoModelForCausalLM, AutoProcessor

MODEL_NAME = "microsoft/Florence-2-base"
processor = None
model = None
device = "cuda" if torch.cuda.is_available() else "cpu"
_model_lock = Lock()


def load_model() -> None:
    global processor, model
    if processor is not None and model is not None:
        return
    with _model_lock:
        if processor is not None and model is not None:
            return
        processor = AutoProcessor.from_pretrained(MODEL_NAME, trust_remote_code=True)
        kwargs: dict[str, Any] = {"trust_remote_code": True}
        if device == "cuda":
            kwargs.update(torch_dtype=torch.float16, low_cpu_mem_usage=True)
        model = AutoModelForCausalLM.from_pretrained(MODEL_NAME, **kwargs).to(device)
        model.eval()


def _as_image(source: str | Image.Image | np.ndarray) -> Image.Image:
    if isinstance(source, Image.Image):
        return source.convert("RGB")
    if isinstance(source, np.ndarray):
        return Image.fromarray(cv2.cvtColor(source, cv2.COLOR_BGR2RGB)).convert("RGB")
    with Image.open(source) as image:
        return image.convert("RGB")


def generate_caption(source: str | Image.Image | np.ndarray) -> str:
    """Caption a path or in-memory image without creating temporary files."""
    load_model()
    image = _as_image(source)
    prompt = "<MORE_DETAILED_CAPTION>"
    inputs = processor(text=prompt, images=image, return_tensors="pt")
    processed = {key: value.to(device, dtype=torch.float16) if device == "cuda" and torch.is_floating_point(value) else value.to(device) for key, value in inputs.items()}
    with torch.inference_mode():
        generated_ids = model.generate(input_ids=processed["input_ids"], pixel_values=processed["pixel_values"], max_new_tokens=200, num_beams=2, do_sample=False)
    decoded = processor.batch_decode(generated_ids, skip_special_tokens=False)[0]
    parsed = processor.post_process_generation(decoded, task=prompt, image_size=image.size)
    return str(parsed.get(prompt, "")).strip()
