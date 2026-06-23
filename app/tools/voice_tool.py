"""
Voice note transcription via OpenAI Whisper.

Takes raw audio bytes recorded in the browser and returns the transcribed text,
which then flows into the normal chat pipeline as if the user had typed it.
"""

from __future__ import annotations

import io

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

_client = OpenAI()


def transcribe_audio(audio_bytes: bytes, filename: str = "voice.wav") -> dict:
    """
    Transcribe recorded audio to English text with Whisper.

    Uses the translations endpoint so the user can speak Arabic *or* English and the
    agent (which is English) always receives English text.

    Returns {"ok": True, "text": str} or {"ok": False, "reason": str}.
    """
    if not audio_bytes:
        return {"ok": False, "reason": "empty audio"}

    buffer = io.BytesIO(audio_bytes)
    buffer.name = filename  # OpenAI SDK infers format from the filename

    try:
        result = _client.audio.translations.create(
            model="whisper-1",
            file=buffer,
        )
    except Exception as exc:  # noqa: BLE001 - surface cleanly to the UI
        return {"ok": False, "reason": f"whisper_error: {exc}"}

    text = (result.text or "").strip()
    if not text:
        return {"ok": False, "reason": "no speech detected"}
    return {"ok": True, "text": text}
