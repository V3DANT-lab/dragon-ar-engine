# KAMEHAMEHA — Anime Energy Beam Engine

A real-time Dragon Ball-style energy attack simulator for Linux.
Charge a blue-white energy sphere between your palms, then release a
cinematic beam blast toward the camera — powered by your actual hands.

Built with **Python + OpenCV + MediaPipe (HandLandmarker) + NumPy**.
All effects are procedural: particle pools, layered 2D beam geometry,
radial shockwaves, electric arcs, screen shake, bloom, flash and
motion blur — no video assets required.

## Features

- **Phase 1 — Charging:** both hands detected via MediaPipe; palms-facing
  pose generates an energy sphere whose intensity grows as the hands
  approach. Rotating orbiting particles, regenerating electric arcs,
  white-hot flickering core.
- **Phase 2 — Charge-up:** particle density ramps with charge time,
  expanding shockwave rings, light flicker, glow layer, on-screen
  charge bar.
- **Phase 3 — Release:** configurable release gesture fires a massive
  multi-layer beam that expands toward the viewer with flowing streaks,
  arcs, particles and shockwaves.
- **Phase 4 — Cinematic:** damped screen shake, motion blur, bloom,
  exposure spike, release flash, gradual beam fade-out.
- Adaptive quality scaling keeps it runnable on 4 GB RAM machines.

## Install

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The MediaPipe hand-landmarker model is already bundled in `models/`
(`hand_landmarker.task`). If missing, download it:

```bash
curl -L -o models/hand_landmarker.task \
  https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task
```

## Run

```bash
python main.py                 # webcam mode (default camera 0)
python main.py --camera 1      # pick another camera
python main.py --demo          # synthetic demo, no camera/hands needed
python main.py --release push  # force a specific release gesture
python main.py --debug         # show live gesture-detection diagnostics
```

### Controls

| Key | Action |
|-----|--------|
| `SPACE` | Manual beam release (while charging) |
| `C` | Clear active beam |
| `Q` / `Esc` | Quit |

Pass `--no-voice` to disable the character voice lines.

## Voice dialogue (ElevenLabs)

The warrior calls out original lines when you start charging, reach full
power, fire the beam, and after a victory — synthesized with ElevenLabs
during setup and cached as MP3s in `kamehameha/voice/`, so playback is
instant and works offline.

Requires `ELEVENLABS_API_KEY` in `.env` (written by
`npx @elevenlabs/cli onboard init`) only when (re)generating audio. To
regenerate or add lines, edit `LINES` in `kamehameha/dialogue.py` and run:

```bash
python -m kamehameha.dialogue
```

Override the voice with `ELEVENLABS_VOICE_ID` in `.env`.

## Gestures

See [GESTURE_GUIDE.md](GESTURE_GUIDE.md) for the full guide. In short:

1. Hold both hands up, **palms facing each other**, hands close together
   at chest height → energy sphere charges between them.
2. Bring hands closer to increase power.
3. Release with **push** (thrust hands toward the camera),
   **spread** (pull hands apart quickly), or `SPACE`.

## Demo mode & screenshots

```bash
python main.py --demo --screenshot shot.png --screenshot-time 2.6   # mid-charge
python main.py --demo --screenshot shot.png --screenshot-time 3.6   # beam blast
```

The demo cycles idle → charge → release every 6 simulated seconds.
`--screenshot-time` is in simulated seconds (charge ≈ 1.2–3.4 s,
release ≈ 3.4 s).

## Tuning

All tunables live in `kamehameha/config.py` (CLI flags for the common
ones): charge distance range, facing threshold, release mode
(`push` / `spread` / `auto` / `key`), beam duration, particle budget,
tracking stride.

If the charge pose doesn't trigger, run with `--debug` and watch the
`facing=` readout — adjust `facing_threshold` (default `0.50`) or the
distance range (`dist_near` / `dist_far`) to match your camera framing.

## Project layout

```
main.py                  entry point
kamehameha/
  config.py              all tunables + CLI
  tracker.py             MediaPipe HandLandmarker wrapper
  gestures.py            charge pose + release state machine
  particles.py           NumPy particle pool (additive rendering)
  effects.py             EnergySphere, BeamBlast, Cinematic
  app.py                 camera loop, compositing, HUD, demo mode
  dialogue.py            ElevenLabs voice lines + local playback
  voice/                 pre-generated dialogue MP3s
models/hand_landmarker.task
screenshots/             sample captures
```

## Performance notes

- Hand detection runs every `tracking_stride` frames (default 2);
  landmarks are reused between detections.
- Particle counts scale with `quality`, which adapts automatically when
  frame time exceeds ~45 ms.
- Effects render on a separate additive overlay plus a blurred glow
  layer — cheap 2D layers instead of true 3D.
