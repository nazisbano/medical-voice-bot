from pathlib import Path

import requests

from settings import Settings, load_settings

MAX_AUDIO_BYTES = 25 * 1024 * 1024
TRANSCRIPTION_URL = "https://api.elevenlabs.io/v1/speech-to-text"
TRANSCRIPTION_MODEL = "scribe_v2_medical"


class TranscriptionError(RuntimeError):
    """Raised when ElevenLabs cannot transcribe the submitted recording."""


def transcribe_audio(
    audio_filepath: str | Path | None,
    settings: Settings | None = None,
) -> str:
    if audio_filepath is None:
        raise ValueError("Please record your voice before submitting.")

    audio_path = Path(audio_filepath)
    if not audio_path.is_file():
        raise ValueError("The recording could not be found. Please record again.")
    audio_size = audio_path.stat().st_size
    if audio_size == 0:
        raise ValueError("The recording is empty. Please record again.")
    if audio_size > MAX_AUDIO_BYTES:
        raise ValueError("The recording must be no larger than 25 MB.")

    settings = settings or load_settings()
    try:
        with audio_path.open("rb") as audio_file:
            response = requests.post(
                TRANSCRIPTION_URL,
                headers={"xi-api-key": settings.eleven_labs_api_key},
                data={
                    "model_id": TRANSCRIPTION_MODEL,
                    "language_code": "en",
                },
                files={"file": (audio_path.name, audio_file)},
                timeout=(10, 60),
            )
        response.raise_for_status()
    except requests.RequestException as error:
        status = error.response.status_code if error.response is not None else None
        if status in (401, 403):
            reason = "an authentication or permission error; check ELEVEN_LABS_API_KEY"
        elif status == 404:
            reason = "an unavailable transcription endpoint or model"
        elif status is not None:
            reason = f"HTTP {status}"
        else:
            reason = "a network error"
        raise TranscriptionError(
            f"Speech transcription failed because of {reason}. Please try again."
        ) from error

    try:
        transcription = response.json()
    except ValueError as error:
        raise TranscriptionError(
            "The transcription service returned an unreadable response."
        ) from error

    transcript = transcription.get("text") if isinstance(transcription, dict) else None
    if not isinstance(transcript, str) or not transcript.strip():
        raise TranscriptionError("The recording could not be transcribed.")
    return transcript.strip()