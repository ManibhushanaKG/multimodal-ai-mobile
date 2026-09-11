from typing import Literal

from pydantic import BaseModel, Field


class ObjectDetection(BaseModel):
    label: str
    confidence: float
    position: str
    distance: str
    area: float
    bbox: list[float]


class AnalysisResponse(BaseModel):
    scene: str = ""
    objects: list[ObjectDetection] = Field(default_factory=list)
    ocr: str = ""
    caption: str = ""
    response: str = ""
    priority_objects: list[ObjectDetection] = Field(default_factory=list)


class VoiceCommandRequest(BaseModel):
    transcript: str = Field(min_length=1, max_length=500)


class VoiceCommandResponse(BaseModel):
    command: Literal[
        "capture",
        "describe_scene",
        "read_text",
        "start_live_mode",
        "stop_live_mode",
        "get_location",
        "stop_assistant",
        "unknown",
    ]
    action: str
    should_capture: bool = False
    should_speak: bool = True
