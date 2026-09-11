"""Turn vision signals into concise, non-repetitive spoken guidance."""

from modules.priority import reliable_objects, sort_objects


def object_sentence(obj: dict) -> str:
    label, position, distance = obj["label"], obj.get("position", "ahead"), obj.get("distance", "")
    if distance in {"very close", "close"}:
        return f"{label.title()} {distance} {position}."
    return f"{label.title()} {position}."


def simplify_scene(caption: str) -> str:
    caption = caption.casefold()
    scene_terms = (("bedroom", ("bedroom", "bunk bed")), ("kitchen", ("kitchen", "refrigerator")), ("office", ("office",)), ("classroom", ("classroom", "blackboard")), ("bathroom", ("bathroom",)))
    return next((scene for scene, terms in scene_terms if any(term in caption for term in terms)), "")


def build_response(added_objects: list[dict], removed_objects: list[dict], caption: str = "", ocr_text: str = "") -> str:
    messages = [object_sentence(obj) for obj in sort_objects(added_objects)[:3]]
    messages.extend(f"{obj['label'].title()} is no longer in view." for obj in removed_objects)
    if ocr_text:
        messages.append(f"Text reads: {ocr_text}.")
    scene = simplify_scene(caption)
    if scene:
        messages.append(f"You appear to be in a {scene}.")
    return " ".join(messages)


def compose_response(objects: list[dict], caption: str = "", ocr_text: str = "") -> str:
    """Create cautious, one-shot guidance from detector, caption, and OCR data."""
    messages = [object_sentence(obj) for obj in reliable_objects(objects)[:3]]
    if ocr_text:
        messages.append(f"Text reads: {ocr_text}.")
    if caption:
        first_sentence = caption.split(".", 1)[0].strip()
        if first_sentence.casefold().startswith("the image shows "):
            first_sentence = first_sentence[16:]
        if first_sentence:
            messages.append(f"Scene: {first_sentence}.")
    return " ".join(messages)
