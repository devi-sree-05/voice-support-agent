"""
tts.py - Text to Speech.
Primary: gTTS (Google TTS — needs internet, natural voice)
Fallback: pyttsx3 (fully offline, robotic but works anywhere)
"""
import io
import os

def synthesize(text: str) -> bytes:
    """
    Convert text to speech audio bytes (MP3).
    Returns MP3 bytes ready to stream to the browser.
    """
    # Try gTTS first (better voice quality)
    try:
        from gtts import gTTS
        tts = gTTS(text=text, lang="en", slow=False)
        buffer = io.BytesIO()
        tts.write_to_fp(buffer)
        buffer.seek(0)
        audio_bytes = buffer.read()
        print(f"[TTS] gTTS synthesized {len(audio_bytes)} bytes")
        return audio_bytes
    except Exception as e:
        print(f"[TTS] gTTS failed ({e}), falling back to pyttsx3")

    # Fallback: pyttsx3 — saves to a temp WAV file, returns bytes
    try:
        import pyttsx3
        import tempfile

        engine = pyttsx3.init()
        engine.setProperty("rate", 160)   # speaking speed
        engine.setProperty("volume", 0.9)

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = tmp.name

        engine.save_to_file(text, tmp_path)
        engine.runAndWait()

        with open(tmp_path, "rb") as f:
            audio_bytes = f.read()

        os.unlink(tmp_path)
        print(f"[TTS] pyttsx3 synthesized {len(audio_bytes)} bytes")
        return audio_bytes

    except Exception as e:
        print(f"[TTS] Both TTS engines failed: {e}")
        return b""
