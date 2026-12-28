"""One sound file per scene: a recording if there is one, else the narrator's voice (eleven.py) or the stand-in voice."""

from __future__ import annotations

import subprocess
import wave
from pathlib import Path

RATE_HZ = 48000
SUFFIXES = (".wav", ".m4a", ".mp3", ".aiff", ".aif")


def own_voice(folder: Path, scene: str) -> Path | None:
    return next((p for s in SUFFIXES if (p := folder / f"{scene}{s}").is_file()), None)


def _to_wav(source: Path, out: Path) -> None:
    # The filter takes away silence after the last word.
    end = "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.15,areverse"
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(source), "-af", end,
                    "-ac", "1", "-ar", str(RATE_HZ), "-c:a", "pcm_s16le", str(out)], check=True)


def narrate(scene: str, text: str, work: Path, voices: Path, voice: str, rate: int, narrator=None) -> tuple[Path, float, bool]:
    """(wav file, seconds, whether it is a narrator's voice and not the stand-in)."""
    out = work / f"{scene}.wav"
    mine = own_voice(voices, scene) or (narrator and narrator.take(scene))
    if mine:
        _to_wav(mine, out)
    else:
        aiff = work / f"{scene}.aiff"
        subprocess.run(["say", "-v", voice, "-r", str(rate), "-o", str(aiff), text], check=True)
        _to_wav(aiff, out)
    with wave.open(str(out)) as sound:
        return out, sound.getnframes() / RATE_HZ, bool(mine)


def join(parts: list[tuple[Path, float, float]], out: Path) -> None:
    """``parts`` is (wav, seconds of silence before it, total seconds of the beat)."""
    with wave.open(str(out), "wb") as whole:
        whole.setnchannels(1)
        whole.setsampwidth(2)
        whole.setframerate(RATE_HZ)
        for path, lead, total in parts:
            with wave.open(str(path)) as sound:
                speech = sound.readframes(sound.getnframes())
            want = round(total * RATE_HZ) * 2
            data = bytes(round(lead * RATE_HZ) * 2) + speech
            whole.writeframes(data[:want] + bytes(max(0, want - len(data))))
