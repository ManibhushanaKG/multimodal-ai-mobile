"""Deterministic voice-command interpretation usable by browser and Flutter clients."""

from app.models.schemas import VoiceCommandResponse


def interpret_voice_command(transcript: str) -> VoiceCommandResponse:
    text = transcript.casefold().strip()
    if "stop" in text and ("assistant" in text or "vision" in text):
        return VoiceCommandResponse(command="stop_assistant", action="Stop listening and speech output.", should_speak=False)
    if "stop" in text and "live" in text:
        return VoiceCommandResponse(command="stop_live_mode", action="Stop live scene analysis.")
    if ("start" in text and "live" in text) or "live mode" in text:
        return VoiceCommandResponse(command="start_live_mode", action="Start live scene analysis every 10 seconds.")
    if "location" in text or "where am i" in text or "where are we" in text:
        return VoiceCommandResponse(command="get_location", action="Get and speak a human-readable location.")
    if "capture" in text or "take" in text and ("photo" in text or "picture" in text):
        return VoiceCommandResponse(command="capture", action="Capture an image, analyze it, then speak the response.", should_capture=True)
    if "read" in text and "text" in text:
        return VoiceCommandResponse(command="read_text", action="Analyze the current image and prioritize OCR output.", should_capture=True)
    if "describe" in text and ("scene" in text or "surround" in text):
        return VoiceCommandResponse(command="describe_scene", action="Analyze the current image and describe the scene.", should_capture=True)
    return VoiceCommandResponse(command="unknown", action="Say capture, describe scene, read text, start or stop live mode, ask for location, or stop assistant.")
