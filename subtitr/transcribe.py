"""Nutqni tanish: faster-whisper (audio ffmpeg orqali beriladi — PyAV muammosisiz)."""
import logging
import subprocess

import numpy as np

log = logging.getLogger(__name__)
_models = {}

MODELS = {"uz": "medium"}          # o'zbekcha uchun kattaroq model aniqroq
DEFAULT_MODEL = "small"


def load_audio(path: str, sr: int = 16000) -> np.ndarray:
    raw = subprocess.run(
        ["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
        check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def transcribe(path: str, lang: str | None) -> tuple[list[dict], str]:
    """(so'zlar, aniqlangan_til). So'z: {start, end, text, seg_end}."""
    from faster_whisper import WhisperModel

    name = MODELS.get(lang or "", DEFAULT_MODEL)
    if name not in _models:
        _models[name] = WhisperModel(name, device="cpu", compute_type="int8")
    audio = load_audio(path)
    if audio.size < 8000:
        return [], lang or ""
    segments, info = _models[name].transcribe(
        audio, language=lang or None, word_timestamps=True, vad_filter=True)
    words = []
    for seg in segments:
        ws = [w for w in (seg.words or []) if w.word.strip()]
        for k, w in enumerate(ws):
            words.append({"start": round(float(w.start), 3), "end": round(float(w.end), 3),
                          "text": w.word.strip(), "seg_end": k == len(ws) - 1})
    log.info("Whisper: model=%s til=%s (%.0f%%) so'zlar=%d", name, info.language,
             100 * (info.language_probability or 0), len(words))
    return words, info.language
