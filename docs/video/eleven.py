"""The narrator's voice, from ElevenLabs. Only the narration's words are sent.

Settings are read from docs/video/voice/eleven.json, which git ignores:
    {"voice": "<voice id>", "key_file": "<file that holds the API key>"}
Every take is kept in voice/takes/ under its words, voice and settings, so an unchanged scene is never paid for twice.
"""

from __future__ import annotations

import base64
import hashlib
import json
from pathlib import Path

import requests

URL = "https://api.elevenlabs.io/v1/text-to-speech"
MODEL = "eleven_multilingual_v2"
SETTINGS = {"stability": 0.5, "similarity_boost": 0.8, "style": 0.0, "use_speaker_boost": True, "speed": 1.0}


class Narrator:
    def __init__(self, folder: Path, texts: dict[str, str]):
        config = json.loads((folder / "eleven.json").read_text(encoding="utf-8"))
        self.voice, self.key_file = config["voice"], Path(config["key_file"]).expanduser()
        self.takes = folder / "takes"
        self.takes.mkdir(parents=True, exist_ok=True)
        self.texts, self.order = texts, list(texts)

    def path(self, scene: str) -> Path:
        stamp = hashlib.sha256(json.dumps([self.texts[scene], self.voice, MODEL, SETTINGS], sort_keys=True).encode())
        return self.takes / f"{scene}-{stamp.hexdigest()[:12]}.mp3"

    def missing(self) -> dict[str, int]:
        """scene -> characters that a new take would use."""
        return {s: len(t) for s, t in self.texts.items() if not self.path(s).is_file()}

    def take(self, scene: str) -> Path:
        out = self.path(scene)
        if out.is_file():
            return out
        at = self.order.index(scene)
        body = {"text": self.texts[scene], "model_id": MODEL, "voice_settings": SETTINGS, "seed": 7001}
        # The neighbours are not spoken; they keep the tone even from scene to scene.
        if at:
            body["previous_text"] = self.texts[self.order[at - 1]]
        if at + 1 < len(self.order):
            body["next_text"] = self.texts[self.order[at + 1]]
        reply = requests.post(f"{URL}/{self.voice}/with-timestamps", params={"output_format": "mp3_44100_128"}, json=body,
                              headers={"xi-api-key": self.key_file.read_text(encoding="utf-8").strip()}, timeout=120)
        if not reply.ok:
            raise SystemExit(f"ElevenLabs answered {reply.status_code} for '{scene}': {reply.text[:300]}")
        data = reply.json()
        out.with_suffix(".json").write_text(json.dumps({"text": self.texts[scene], "alignment": data["alignment"]}))
        out.write_bytes(base64.b64decode(data["audio_base64"]))
        return out
