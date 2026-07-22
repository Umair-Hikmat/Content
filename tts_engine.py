"""
tts_engine.py
Generates voiceover audio files for each slide of the quiz.

Primary engine: edge-tts (free, natural neural voices, requires outbound
internet access to Microsoft's endpoint — works fine on Streamlit Cloud).

Fallback engine: gTTS (Google Translate TTS) — used automatically if
edge-tts fails (e.g. blocked network) so the app still produces a video.
"""

import asyncio
import os
import tempfile
from typing import Optional

from themes import VOICE_PRESETS, GTTS_PRESETS


def _run_async(coro):
    """Run an async coroutine safely, whether or not a loop is already running
    (Streamlit's execution model can vary between environments)."""
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(asyncio.run, coro)
                return future.result()
        else:
            return loop.run_until_complete(coro)
    except RuntimeError:
        return asyncio.run(coro)


async def _edge_tts_save(text: str, voice_id: str, out_path: str, rate: str = "+0%"):
    import edge_tts  # imported lazily so app still loads if package missing
    communicate = edge_tts.Communicate(text, voice_id, rate=rate)
    await communicate.save(out_path)


def synthesize_speech(
    text: str,
    voice_label: str,
    out_path: str,
    rate_percent: int = 0,
    engine_preference: str = "edge-tts",
) -> str:
    """
    Synthesize `text` to an mp3 file at `out_path`.
    Returns the engine actually used ("edge-tts" or "gtts") so the UI can
    report it, and raises RuntimeError only if BOTH engines fail.
    """
    text = (text or "").strip()
    if not text:
        text = " "  # avoid TTS errors on empty strings; renders near-silence

    rate_str = f"{'+' if rate_percent >= 0 else ''}{rate_percent}%"
    errors = []

    if engine_preference == "edge-tts":
        voice_id = VOICE_PRESETS.get(voice_label, "en-US-AriaNeural")
        try:
            _run_async(_edge_tts_save(text, voice_id, out_path, rate_str))
            if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
                return "edge-tts"
        except Exception as e:  # noqa: BLE001
            errors.append(f"edge-tts failed: {e}")

    # Fallback: gTTS
    try:
        from gtts import gTTS
        lang, tld = GTTS_PRESETS.get("English (US)", ("en", "us"))
        # try to pick a matching accent if the label hints at one
        for key, (l, t) in GTTS_PRESETS.items():
            if key.split(" ")[1].strip("()") .lower() in voice_label.lower():
                lang, tld = l, t
                break
        tts = gTTS(text=text, lang=lang, tld=tld, slow=False)
        tts.save(out_path)
        if os.path.exists(out_path) and os.path.getsize(out_path) > 0:
            return "gtts"
    except Exception as e:  # noqa: BLE001
        errors.append(f"gTTS failed: {e}")

    raise RuntimeError(
        "All TTS engines failed. Details: " + " | ".join(errors)
    )


def get_audio_duration(path: str) -> float:
    """Return duration in seconds using pydub (falls back to mutagen-free estimate)."""
    try:
        from pydub import AudioSegment
        audio = AudioSegment.from_file(path)
        return len(audio) / 1000.0
    except Exception:
        # Rough fallback: assume ~150 words per minute if we truly can't probe it
        return 3.0
