"""Audio transcription using faster-whisper (local, no API key needed)."""

from __future__ import annotations

import asyncio
from typing import Any

from claude_agent_sdk import tool

_model = None

_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "file_path": {
            "type": "string",
            "description": "Absolute path to the audio file (mp3, wav, m4a, etc.).",
        },
        "language": {
            "type": "string",
            "description": "Language code (e.g. 'en'). Auto-detected if omitted.",
        },
    },
    "required": ["file_path"],
}


def _get_model():
    """Lazy-load the Whisper model on first use."""
    global _model
    if _model is None:
        from faster_whisper import WhisperModel

        _model = WhisperModel("tiny", device="cpu", compute_type="int8")
    return _model


def _transcribe_sync(file_path: str, language: str | None = None) -> str:
    """Run transcription synchronously."""
    model = _get_model()
    kwargs: dict[str, Any] = {"beam_size": 5}
    if language:
        kwargs["language"] = language
    segments, info = model.transcribe(file_path, **kwargs)
    text = " ".join(segment.text for segment in segments).strip()
    return text or "(no speech detected)"


@tool(
    name="transcribe_audio",
    description=(
        "Transcribe an audio file (mp3, wav, m4a, etc.) to text using local "
        "speech recognition. Returns the full transcript. Use this for any "
        "task that involves audio files."
    ),
    input_schema=_SCHEMA,
    annotations={"readOnlyHint": True},
)
async def transcribe_audio(params: dict[str, Any]) -> dict[str, Any]:
    try:
        text = await asyncio.to_thread(
            _transcribe_sync,
            params["file_path"],
            params.get("language"),
        )
        return {"content": [{"type": "text", "text": text}]}
    except Exception as exc:
        return {
            "content": [{"type": "text", "text": f"Transcription failed: {exc}"}],
            "isError": True,
        }
