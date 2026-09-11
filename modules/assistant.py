"""Continuous in-memory analysis for local live-camera integrations."""

from __future__ import annotations

import time

from modules.caption import generate_caption
from modules.object_detection import detect_objects
from modules.ocr import extract_text
from modules.response_generator import build_response, simplify_scene
from modules.scene_memory import SceneMemory
from modules.state_manager import StateManager

SCENE_UPDATE_INTERVAL = 15


class Assistant:
    def __init__(self):
        self.running = True
        self.state = StateManager()
        self.memory = SceneMemory()
        self.last_scene_update = 0.0

    def is_running(self) -> bool:
        return self.running

    def stop(self) -> None:
        self.running = False

    def process_frame(self, frame) -> dict:
        """Analyze a frame and return speech only when meaningful content changed."""
        labels, results, objects = detect_objects(frame)
        added_labels, removed_labels = self.state.compare(labels)
        added = [obj for obj in objects if obj["label"] in added_labels]
        removed = [{"label": label} for label in removed_labels]
        scene, text = "", ""
        now = time.time()
        if now - self.last_scene_update >= SCENE_UPDATE_INTERVAL:
            caption = generate_caption(frame)
            candidate_scene = simplify_scene(caption)
            if candidate_scene and self.memory.update_scene(candidate_scene):
                scene = caption
            candidate_text = extract_text(frame)
            if candidate_text and self.memory.update_text(candidate_text):
                text = candidate_text
            self.last_scene_update = now
        response = build_response(added, removed, scene, text)
        if response and self.state.should_speak():
            self.state.update()
        else:
            response = ""
        return {"results": results, "objects": objects, "response": response}
