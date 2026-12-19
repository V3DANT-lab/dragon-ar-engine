"""Configuration for the Kamehameha engine."""
from __future__ import annotations

import argparse
from dataclasses import dataclass, field


@dataclass
class Config:
    # Camera
    camera_index: int = 0
    frame_width: int = 960
    frame_height: int = 540
    mirror: bool = True

    # Tracking
    max_hands: int = 2
    min_detection_confidence: float = 0.5
    min_tracking_confidence: float = 0.5

    # Charging pose
    # Normalized-image distance between the two wrists that maps to charge power.
    dist_near: float = 0.10      # hands touching -> power 1.0
    dist_far: float = 0.30       # hands apart  -> power 0.0
    facing_threshold: float = 0.50  # min palm-facing score to count as "palms facing each other"
    pose_hold_time: float = 0.12    # seconds pose must be held before charging starts
    pose_lost_time: float = 0.45    # seconds pose may be lost before charge fully decays

    # Release gesture: "push" (hands thrust toward camera), "spread" (hands pulled apart),
    # "auto" (either), "key" (spacebar only, for testing / accessibility)
    release_mode: str = "auto"
    push_scale_delta: float = 0.18    # relative hand-scale increase that counts as a push
    spread_dist_delta: float = 0.05   # normalized wrist-distance increase that counts as a spread
    release_cooldown: float = 1.2     # seconds before another beam can be charged

    # Beam
    beam_duration: float = 1.7        # seconds the beam stays visible
    beam_fade_fraction: float = 0.45  # last fraction of life used for fade-out

    # Effects intensity (0.0 - 2.0 multiplier)
    effect_scale: float = 1.0

    # Rendering / performance
    target_fps: int = 30
    tracking_stride: int = 2      # run hand detection every N frames, reuse between
    max_particles: int = 900
    debug: bool = False

    # Voice dialogue (ElevenLabs TTS, pre-generated wav files)
    voice: bool = True

    # Modes
    demo: bool = False          # synthetic demo (no camera / no hands needed)
    screenshot: str | None = None      # output path for a demo-mode screenshot
    screenshot_time: float = 2.6       # simulated second at which to capture it


def parse_args(argv: list[str] | None = None) -> Config:
    p = argparse.ArgumentParser(description="Kamehameha energy beam simulator")
    p.add_argument("--camera", type=int, default=0)
    p.add_argument("--width", type=int, default=960)
    p.add_argument("--height", type=int, default=540)
    p.add_argument("--no-mirror", action="store_true")
    p.add_argument("--release", choices=["push", "spread", "auto", "key"], default="auto")
    p.add_argument("--demo", action="store_true", help="run synthetic demo without a camera")
    p.add_argument("--screenshot", type=str, default=None,
                   help="demo mode: save a screenshot to this path")
    p.add_argument("--screenshot-time", type=float, default=2.6,
                   help="demo mode: simulated second to capture (default 2.6 = mid-charge)")
    p.add_argument("--debug", action="store_true")
    p.add_argument("--no-voice", action="store_true",
                   help="disable character voice lines")
    args = p.parse_args(argv)

    cfg = Config(
        camera_index=args.camera,
        frame_width=args.width,
        frame_height=args.height,
        mirror=not args.no_mirror,
        release_mode=args.release,
        demo=args.demo,
        screenshot=args.screenshot,
        screenshot_time=args.screenshot_time,
        debug=args.debug,
        voice=not args.no_voice,
    )
    return cfg
