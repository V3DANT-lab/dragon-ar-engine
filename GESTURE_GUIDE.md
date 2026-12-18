# Gesture Guide

## The charge pose (Kamehameha stance)

1. Stand ~1–1.5 m from the camera, hands visible in frame.
2. Hold **both hands up in front of your chest**, palms facing **each
   other** (like you're holding a ball between your hands).
3. Keep your hands **close together** — roughly 10–30 cm apart.
4. Hold the pose for ~0.15 s. A blue energy sphere appears between your
   palms and starts charging.

### Power control

- **Closer hands → more power.** Bring your palms toward each other to
  intensify the sphere (watch the charge bar at the bottom of the screen).
- The sphere keeps growing while you hold the pose, up to ~1.4 s.

### Release gestures

Pick one (configurable with `--release`):

| Gesture | How to do it | Notes |
|---------|--------------|-------|
| **Push** (default) | While charging, thrust both hands quickly **toward the camera** | Most cinematic; hands appear to grow as they approach |
| **Spread** | While charging, pull your hands quickly **apart** | Good if push is inconsistent |
| **Auto** | Either push or spread triggers the beam | Default mode |
| **Key** | Press `SPACE` while charging | Fallback / accessibility / testing |

After release there is a ~1.2 s cooldown before you can charge again.

## Tips & troubleshooting

- **Nothing charges?** Run `python main.py --debug`. The HUD shows
  `facing=` (needs ≥ ~0.5), `dist=` (hands must be within ~0.36 normalized
  units) and the current state. If `facing` stays low, your palms may not
  be detected as perpendicular to the line between hands — try holding
  hands more level, fingers relaxed, palms truly parallel to each other.
- **Charges but won't release?** Use `SPACE`, or switch to
  `--release spread` / `--release key`.
- **Hands not detected?** Ensure decent lighting, hands fully in frame,
  and nothing occluding them. Try `--camera 1` if you have a second cam.
- **Mirrored view?** The preview is mirrored like a selfie camera (your
  right hand appears on the left). Use `--no-mirror` to disable.
- **Low FPS?** The engine degrades particle counts automatically. You can
  also lower `--width/--height` or increase the tracking stride in
  `kamehameha/config.py`.
