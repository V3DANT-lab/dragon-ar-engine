"""Character dialogue: original warrior-style voice lines via ElevenLabs TTS.

Lines are pre-generated into ``kamehameha/voice/*.wav`` so playback at runtime
is instant and works offline. If a file is missing and an API key is
available, it is synthesized lazily in a background thread.

Environment:
    ELEVENLABS_API_KEY   required only for (re)generating audio
    ELEVENLABS_VOICE_ID  optional voice override (default: a pre-made voice)
"""
from __future__ import annotations

import os
import random
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

VOICE_DIR = Path(__file__).resolve().parent / "voice"
MODEL_ID = "eleven_v4"
DEFAULT_VOICE_ID = "SOYHLrjzK2X1ezoPC6cr"  # Harry - Fierce Warrior (pre-made)
TEXT_HOLD_SECONDS = 3.0

# Original lines written for this project — no copyrighted quotes.
# Keys are event names; values are pools of (line_id, spoken text).
LINES: dict[str, list[tuple[str, str]]] = {
    "charge_start": [
        ("cs1", "Here we go!"),
        ("cs2", "Let's do this!"),
        ("cs3", "Charging up! Feel the energy!"),
        ("cs4", "Alright, power's building!"),
    ],
    "charge_full": [
        ("cf1", "It's charging to MAXIMUM!"),
        ("cf2", "Full power — here it comes!"),
        ("cf3", "The energy is peaking! Release it!"),
        ("cf4", "This is gonna be a BIG one!"),
    ],
    "release": [
        ("r1", "KAMEHAMEHA!!"),
        ("r2", "Take this!"),
        ("r3", "Feel the power of a thousand suns!"),
        ("r4", "Eat beam!"),
    ],
    "victory": [
        ("v1", "Too easy! My training paid off!"),
        ("v2", "Nailed it! One shot, one beam!"),
        ("v3", "That's how it's done, warrior style!"),
        ("v4", "Another victory for hard training!"),
    ],
}

_STRONG_INTENSITY = 0.7  # blasts at/above this shout "KAMEHAMEHA!!"
_ICONIC_LINE = "r1"


def _voice_id() -> str:
    return os.environ.get("ELEVENLABS_VOICE_ID", DEFAULT_VOICE_ID)


def audio_path(event: str, line_id: str) -> Path:
    return VOICE_DIR / f"{event}_{line_id}.mp3"


def all_audio_files() -> list[tuple[str, str, Path]]:
    return [(ev, lid, audio_path(ev, lid)) for ev, pool in LINES.items()
            for lid, _ in pool]


def _client():
    from dotenv import load_dotenv
    load_dotenv()
    from elevenlabs import ElevenLabs
    return ElevenLabs()


def generate_line(event: str, line_id: str, text: str) -> Path:
    """Synthesize one line with ElevenLabs and cache it as MP3."""
    client = _client()
    VOICE_DIR.mkdir(parents=True, exist_ok=True)
    out = audio_path(event, line_id)
    audio = client.text_to_speech.convert(
        text=text,
        voice_id=_voice_id(),
        model_id=MODEL_ID,
        output_format="mp3_44100_128",
    )
    with open(out, "wb") as f:
        for chunk in audio:
            f.write(chunk)
    return out


def generate_all() -> list[Path]:
    """Generate every dialogue line. Used by ``python -m kamehameha.dialogue``."""
    made = []
    for event, pool in LINES.items():
        for line_id, text in pool:
            path = audio_path(event, line_id)
            if path.exists():
                print(f"[skip] {path.name} exists")
                continue
            generate_line(event, line_id, text)
            print(f"[made] {path.name}")
            made.append(path)
    return made


def _players() -> list[list[str]]:
    return [
        ["mpv", "--no-video", "--really-quiet", "--audio-display=no"],
        ["ffplay", "-nodisp", "-autoexit", "-loglevel", "quiet"],
    ]


class Dialogue:
    """Plays character voice lines. Safe to call every frame; cheap when idle."""

    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self._pool = ThreadPoolExecutor(max_workers=2, thread_name_prefix="tts")
        self._pending: set[str] = set()
        self._lock = threading.Lock()
        self._players = _players()
        self.current_text = ""      # for HUD display
        self._text_until = 0.0

    # ------------------------------------------------------------------
    def _pick(self, event: str) -> tuple[str, str] | None:
        pool = LINES.get(event)
        return random.choice(pool) if pool else None

    def _play_file(self, path: Path) -> None:
        for player in self._players:
            try:
                subprocess.Popen([*player, str(path)],
                                 stdout=subprocess.DEVNULL,
                                 stderr=subprocess.DEVNULL)
                return
            except FileNotFoundError:
                continue

    def _speak(self, event: str, line_id: str, text: str) -> str | None:
        """Queue playback of one line; returns text for the HUD."""
        if not self.enabled:
            return None
        path = audio_path(event, line_id)
        if path.exists():
            self._play_file(path)
        else:
            key = f"{event}:{line_id}"
            with self._lock:
                already = key in self._pending
                if not already:
                    self._pending.add(key)
            if not already:
                def job() -> None:
                    try:
                        generate_line(event, line_id, text)
                        self._play_file(path)
                    except Exception as exc:  # no key / offline / quota — stay silent
                        print(f"[dialogue] TTS failed for {key}: {exc}")
                    finally:
                        with self._lock:
                            self._pending.discard(key)
                self._pool.submit(job)
        self.current_text = text
        self._text_until = time.monotonic() + TEXT_HOLD_SECONDS
        return text

    # ------------------------------------------------------------------
    def say(self, event: str) -> str | None:
        """Trigger a random line for ``event`` (e.g. 'charge_start')."""
        pick = self._pick(event)
        return self._speak(event, *pick) if pick else None

    def say_release(self, intensity: float) -> str | None:
        """Release line; big blasts get the iconic 'KAMEHAMEHA!!' shout."""
        if intensity >= _STRONG_INTENSITY:
            return self._speak("release", _ICONIC_LINE, "KAMEHAMEHA!!")
        return self.say("release")

    def update_hud_text(self) -> str:
        return self.current_text if time.monotonic() < self._text_until else ""

    def close(self) -> None:
        self._pool.shutdown(wait=False)


if __name__ == "__main__":
    generate_all()
