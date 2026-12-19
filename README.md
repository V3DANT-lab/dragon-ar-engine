<p align="center">
  <h1 align="center">⚡ KAMEHAMEHA — Anime Energy Beam Engine</h1>
  <p align="center">
    Charge a blue-white energy sphere between your palms, then release a cinematic
    beam blast toward the camera — powered by your actual hands. Built with
    Python + OpenCV + MediaPipe + NumPy. All effects procedural; no video assets.
  </p>
</p>

<p align="center">
  <a href="https://github.com/V3DANT-lab/dragon-ar-engine"><img src="https://img.shields.io/badge/View%20on-GitHub-181717?style=for-the-badge&logo=github" alt="GitHub"/></a>
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/OpenCV-5C3EE8?style=for-the-badge" alt="OpenCV"/>
  <img src="https://img.shields.io/badge/MediaPipe-4CAF50?style=for-the-badge" alt="MediaPipe"/>
  <img src="https://img.shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy" alt="NumPy"/>
  <img src="https://img.shields.io/badge/ElevenLabs-voice-ff6b6b?style=for-the-badge" alt="ElevenLabs"/>
  <img src="https://img.shields.io/badge/Platform-Linux-lightgrey?style=for-the-badge" alt="Linux"/>
  <img src="https://img.shields.io/badge/RAM-4GB%20Friendly-8BC34A?style=for-the-badge" alt="Low RAM"/>
</p>

---

## 📺 Visual Preview

Sample captures from demo mode:

<div align="center">
  <table>
    <tr>
      <td><b>Idle</b></td>
      <td><b>Charging</b></td>
      <td><b>Beam Release</b></td>
    </tr>
    <tr>
      <td><img src="https://raw.githubusercontent.com/V3DANT-lab/dragon-ar-engine/main/screenshots/idle.png" width="260" alt="Idle pose"/></td>
      <td><img src="https://raw.githubusercontent.com/V3DANT-lab/dragon-ar-engine/main/screenshots/charge.png" width="260" alt="Energy sphere charging"/></td>
      <td><img src="https://raw.githubusercontent.com/V3DANT-lab/dragon-ar-engine/main/screenshots/beam.png" width="260" alt="Beam blast"/></td>
    </tr>
  </table>
</div>

---

## 📖 About

**KAMEHAMEHA — Anime Energy Beam Engine** is a real-time Dragon Ball-style energy attack simulator for Linux. Detect both hands via MediaPipe, hold them palm-facing to charge an energy sphere whose intensity grows as your hands approach, then release a massive multi-layer beam that expands toward the viewer — flowing streaks, electric arcs, particle swarms, and layered radial shockwaves.

Every visual is generated procedurally: particle pools, layered 2D beam geometry, radial shockwaves, electric arcs, screen shake, bloom, flash, and motion blur. No video assets required. Adaptive quality scaling keeps it running on a 4 GB RAM machine.

---

## ⚡ The Four Phases

| Phase | What Happens | Visuals |
|-------|--------------|---------|
| **1 — Charging** | Both hands detected; palms-facing pose generates an energy sphere. Intensity grows as hands approach. | Rotating orbiting particles, regenerating electric arcs, white-hot flickering core |
| **2 — Charge-up** | Particle density ramps with charge time; expanding shockwave rings; on-screen charge bar. | Shockwave rings, light flicker, glow layer, charge bar |
| **3 — Release** | Configurable release gesture fires a massive beam expanding toward the viewer. | Flowing streaks, electric arcs, particles, shockwaves |
| **4 — Cinematic** | Damped screen shake, bloom, exposure spike, release flash, gradual beam fade-out. | Screen shake, motion blur, bloom, exposure spike, release flash |

---

## 🛠 Technology Stack

<p align="center">
  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python"/>
  <img src="https://img.shields.io/badge/OpenCV-5C3EE8?style=for-the-badge" alt="OpenCV"/>
  <img src="https://img.shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy" alt="NumPy"/>
  <img src="https://img.shields.io/badge/MediaPipe-4CAF50?style=for-the-badge" alt="MediaPipe"/>
  <img src="https://img.shields.io/badge/ElevenLabs-ff6b6b?style=for-the-badge" alt="ElevenLabs (voice)"/>
  <img src="https://img.shields.io/badge/python--dotenv-yellow?style=for-the-badge" alt="python-dotenv"/>
</p>

| Layer | Technology | Role |
|-------|-----------|------|
| Language | Python | Application logic |
| Computer Vision | OpenCV | Camera capture, compositing, blur, display |
| Hand Tracking | MediaPipe HandLandmarker | Hand landmarks, charge/release gestures |
| Math / Arrays | NumPy | Particle pool, beam geometry |
| Voice (optional) | ElevenLabs + python-dotenv | Character voice lines, cached as MP3 |

---

## ⚙️ How It Works

```
camera → MediaPipe HandLandmarker → charge pose + release state machine →
EnergySphere / BeamBlast / Cinematic effects → particle pool (additive) →
composite + HUD → display / record / screenshot
```

1. **Tracking** — MediaPipe HandLandmarker (Tasks API, model bundled in `models/`) returns 21 landmarks per hand in VIDEO mode.
2. **Gesture State Machine** — Detects the charge pose (palms facing each other) and release modes (`push`, `spread`, `auto`, or `key`).
3. **Effects** — `EnergySphere`, `BeamBlast`, and `Cinematic` classes render additive layers: particles, streaks, arcs, shockwaves, bloom, and screen shake.
4. **Audio** — ElevenLabs voice lines are generated once and cached in `kamehameha/voice/` for instant offline playback (`ELEVENLABS_API_KEY` in `.env` only needed to regenerate).

---

## 🗂 Project Layout

```
dragon-ar-engine/
├── main.py                  # Entry point
├── run.sh                   # Launcher (uses project venv)
├── requirements.txt         # Python dependencies
├── README.md                # This file
├── .gitignore
├── .env                     # ELEVENLABS_API_KEY — gitignored, NOT committed
├── GESTURE_GUIDE.md         # Full gesture guide
├── models/
│   └── hand_landmarker.task # MediaPipe model (bundled)
├── screenshots/
│   ├── idle.png
│   ├── charge.png
│   └── beam.png
├── kamehameha/
│   ├── __init__.py
│   ├── app.py               # Camera loop, compositing, HUD, demo mode
│   ├── config.py            # All tunables + CLI
│   ├── tracker.py           # MediaPipe HandLandmarker wrapper
│   ├── gestures.py          # Charge pose + release state machine
│   ├── particles.py         # NumPy particle pool (additive rendering)
│   ├── effects.py           # EnergySphere, BeamBlast, Cinematic
│   ├── dialogue.py          # ElevenLabs voice lines + local playback
│   ├── voice/               # Pre-generated dialogue MP3s
│   └── dialogue.py          # Voice line regeneration
```

---

## 🚀 Installation & Setup

### Install dependencies

```bash
git clone https://github.com/V3DANT-lab/dragon-ar-engine.git
cd dragon-ar-engine
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The MediaPipe hand-landmarker model is already bundled in `models/hand_landmarker.task`. If missing, download it:

```bash
curl -L -o models/hand_landmarker.task \
  https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task
```

### Run

```bash
python main.py                 # webcam mode (default camera 0)
python main.py --camera 1      # pick another camera
python main.py --demo          # synthetic demo, no camera/hands needed
python main.py --release push  # force a specific release gesture
python main.py --debug         # show live gesture-detection diagnostics
```

Pass `--no-voice` to disable the character voice lines.

### Demo mode & screenshots

```bash
python main.py --demo --screenshot shot.png --screenshot-time 2.6   # mid-charge
python main.py --demo --screenshot shot.png --screenshot-time 3.6   # beam blast
```

The demo cycles idle → charge → release every 6 simulated seconds. `--screenshot-time` is in simulated seconds (charge ≈ 1.2–3.4 s, release ≈ 3.4 s).

---

## 🎮 Controls

| Key | Action |
|-----|--------|
| `SPACE` | Manual beam release (while charging) |
| `C` | Clear active beam |
| `Q` / `Esc` | Quit |

**Gestures:**
1. Hold both hands up, **palms facing each other**, at chest height → energy sphere charges between them.
2. Bring hands closer to increase power.
3. Release with **push** (thrust hands toward the camera), **spread** (pull hands apart quickly), or `SPACE`.

---

## 🔊 Voice Dialogue (ElevenLabs)

The warrior calls out original lines when you start charging, reach full power, fire the beam, and after a victory — synthesized with ElevenLabs during setup and cached as MP3s in `kamehameha/voice/`, so playback is instant and works offline.

Requires `ELEVENLABS_API_KEY` in `.env` (written by `npx @elevenlabs/cli onboard init`) only when (re)generating audio. To regenerate or add lines, edit `LINES` in `kamehameha/dialogue.py` and run:

```bash
python -m kamehameha.dialogue
```

Override the voice with `ELEVENLABS_VOICE_ID` in `.env`.

> ⚠️ `.env` contains your API key and is **gitignored** — it will never be committed. A `.env.example` with placeholder values can be added if you want to document the expected keys.

---

## 🔧 Tuning

All tunables live in `kamehameha/config.py` (CLI flags for the common ones): charge distance range, facing threshold, release mode (`push` / `spread` / `auto` / `key`), beam duration, particle budget, tracking stride.

If the charge pose doesn't trigger, run with `--debug` and watch the `facing=` readout — adjust `facing_threshold` (default `0.50`) or the distance range (`dist_near` / `dist_far`) to match your camera framing.

---

## ⚡ Performance Notes

- Hand detection runs every `tracking_stride` frames (default 2); landmarks are reused between detections.
- Particle counts scale with `quality`, which adapts automatically when frame time exceeds ~45 ms.
- Effects render on a separate additive overlay plus a blurred glow layer — cheap 2D layers instead of true 3D.
- Designed for 4 GB RAM machines.

---

## 🗺 Roadmap

- Add more energy attack types (e.g., Final Flash, Galick Gun)
- Add two-player local mode (charge and clash beams)
- Add more voice lines and character options
- Add beam struggle mini-game when two beams collide

---

## 🤝 Contributing

1. Fork the repository.
2. Create a feature branch (`git checkout -b feature/your-feature`).
3. Commit your changes (`git commit -m "Add: your feature"`).
4. Push to the branch (`git push origin feature/your-feature`).
5. Open a Pull Request.

Please keep changes consistent with the procedural, engine-free design philosophy.

---

## 📄 License & Acknowledgements

This is a fan project inspired by the Dragon Ball anime universe. It is not affiliated with or endorsed by the original creators. Built with Python, OpenCV, MediaPipe, NumPy, and ElevenLabs (optional voice).

---

<p align="center">
  <b>KAA… MEE… HA… MEE… HAA!</b> 💥
</p>

<p align="center">
  <a href="https://github.com/V3DANT-lab/dragon-ar-engine">🔗 Repository</a> ·
  <a href="https://github.com/V3DANT-lab/dragon-ar-engine/issues">🐛 Report Bug</a> ·
  <a href="https://github.com/V3DANT-lab/dragon-ar-engine/requests">✨ Request Feature</a>
</p>
