from fastapi import APIRouter

from app.models.schemas import VoiceCommandRequest, VoiceCommandResponse
from app.services.commands import interpret_voice_command

router = APIRouter(tags=["voice"])


@router.post("/voice-command", response_model=VoiceCommandResponse)
async def voice_command(request: VoiceCommandRequest) -> VoiceCommandResponse:
    return interpret_voice_command(request.transcript)
