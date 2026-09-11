"""Priority rules for safety-relevant detected objects."""

HIGH_PRIORITY = {"person", "car", "truck", "bus", "motorcycle", "bicycle", "chair", "stairs", "door", "dog", "cat"}
MEDIUM_PRIORITY = {"cell phone", "laptop", "backpack", "bottle", "cup", "book", "handbag", "keyboard", "mouse"}
SAFETY_CRITICAL = {"person", "car", "truck", "bus", "motorcycle", "bicycle", "stairs"}


def get_priority(label: str) -> int:
    label = label.casefold()
    if label in HIGH_PRIORITY:
        return 3
    if label in MEDIUM_PRIORITY:
        return 2
    return 1


def sort_objects(objects: list[dict]) -> list[dict]:
    """Sort safety first, then nearer and more confident objects."""
    distance_rank = {"very close": 3, "close": 2, "medium distance": 1, "far": 0}
    return sorted(objects, key=lambda obj: (get_priority(obj["label"]), distance_rank.get(obj.get("distance"), 0), obj.get("confidence", 0)), reverse=True)


def reliable_objects(objects: list[dict], confidence: float = 0.80) -> list[dict]:
    """Keep only reliable detections for spoken safety guidance.

    Safety-critical classes use a slightly lower threshold so nearby people and
    vehicles are still announced. Other COCO labels must clear 80% confidence.
    The raw API object list remains available for diagnostics.
    """
    return sort_objects([
        obj for obj in objects
        if obj.get("confidence", 0) >= confidence
        or (obj.get("label", "").casefold() in SAFETY_CRITICAL and obj.get("confidence", 0) >= 0.70)
    ])
