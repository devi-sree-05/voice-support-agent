"""
stt.py - Speech to Text using faster-whisper (tiny model, runs on CPU)
"""

import io
import numpy as np
from faster_whisper import WhisperModel

# Load once at startup — tiny model is ~75MB, fast on CPU
_model = None

def get_model():
    global _model
    if _model is None:
        print("[STT] Loading Whisper tiny model...")
        _model = WhisperModel("tiny", device="cpu", compute_type="int8")
        print("[STT] Model loaded.")
    return _model


def transcribe_audio(audio_bytes: bytes) -> str:
    """
    Transcribe raw audio bytes (WAV format) to text.
    Returns the transcribed string.
    """
    model = get_model()

    # Write bytes to a buffer faster-whisper can read
    audio_buffer = io.BytesIO(audio_bytes)

    segments, info = model.transcribe(audio_buffer, beam_size=5, language="en")

    transcript = " ".join([seg.text.strip() for seg in segments])
    print(f"[STT] Transcribed: {transcript}")
    return transcript.strip()
