import tempfile
import time
import uuid
from pathlib import Path

import httpx
from elevenlabs import ElevenLabs, save
from elevenlabs.core.api_error import ApiError

from settings import Settings, load_settings

VOICE_ID = "EXAVITQu4vr4xnSDxMaL"
TTS_MODEL = "eleven_turbo_v2"
_AUDIO_DIRECTORY = tempfile.TemporaryDirectory(prefix="medical-voice-bot-")
_AUDIO_RETENTION_SECONDS = 3600


class SpeechSynthesisError(RuntimeError):
    """Raised when ElevenLabs cannot create the spoken response."""


def _speech_api_error_message(error: ApiError) -> str:
    status = getattr(error, "status_code", None)
    if status in (401, 403):
        return "ElevenLabs rejected the API key or permissions. Check your key access."
    if status == 404:
        return "The configured ElevenLabs voice or model is unavailable."
    return "ElevenLabs rejected the speech request. Check voice and key access."


def _remove_expired_audio() -> None:
    current_time = time.time()
    for path in Path(_AUDIO_DIRECTORY.name).glob("*.mp3"):
        try:
            is_expired = (
                current_time - path.stat().st_mtime > _AUDIO_RETENTION_SECONDS
            )
        except FileNotFoundError:
            continue
        if is_expired:
            path.unlink(missing_ok=True)


def text_to_speech(
    in_text: str,
    settings: Settings | None = None,
) -> str:
    if not in_text or not in_text.strip():
        raise ValueError("There is no response text to turn into speech.")

    settings = settings or load_settings()
    _remove_expired_audio()
    client = ElevenLabs(api_key=settings.eleven_labs_api_key)
    try:
        audio = client.generate(
            text=in_text,
            voice=VOICE_ID,
            model=TTS_MODEL,
            output_format="mp3_22050_32",
        )
    except ApiError as error:
        raise SpeechSynthesisError(_speech_api_error_message(error)) from error
    except httpx.HTTPError as error:
        raise SpeechSynthesisError(
            "Could not reach ElevenLabs to generate speech. Please try again."
        ) from error

    audio_path = Path(_AUDIO_DIRECTORY.name) / f"{uuid.uuid4().hex}.mp3"
    saved = False
    try:
        save(audio, str(audio_path))
        if not audio_path.is_file() or audio_path.stat().st_size == 0:
            raise SpeechSynthesisError("ElevenLabs returned an empty audio file.")
        saved = True
    except ApiError as error:
        raise SpeechSynthesisError(_speech_api_error_message(error)) from error
    except httpx.HTTPError as error:
        raise SpeechSynthesisError(
            "Could not download the generated speech. Please try again."
        ) from error
    except OSError as error:
        raise SpeechSynthesisError(
            "The temporary speech file could not be saved."
        ) from error
    finally:
        if not saved:
            audio_path.unlink(missing_ok=True)

    return str(audio_path)
