"""Gesture recognition: palms-facing charge pose + release gestures.

All landmark math runs in normalized MediaPipe coordinates (x, y in [0,1],
z is relative depth). Angles/directions use x/y; palm normals use full 3D.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .config import Config
from .tracker import INDEX_MCP, MIDDLE_MCP, PINKY_MCP, WRIST

IDLE = "IDLE"
CHARGING = "CHARGING"
COOLDOWN = "COOLDOWN"


@dataclass
class GestureOutput:
    state: str = IDLE
    power: float = 0.0          # 0..1 from hand spacing
    charge_level: float = 0.0   # 0..1 ramp while charging
    intensity: float = 0.0      # combined 0..1 driving effect strength
    center: tuple[float, float] = (0.5, 0.5)   # normalized energy-sphere center
    radius_norm: float = 0.0    # suggested sphere radius, fraction of frame height
    released: str | None = None # "push" | "spread" | "key" on the frame it triggers
    hands: list = field(default_factory=list)
    debug: dict = field(default_factory=dict)


def _unit(v: np.ndarray) -> np.ndarray:
    n = float(np.linalg.norm(v))
    return v / n if n > 1e-6 else v


def _palm_normal(lm: np.ndarray) -> np.ndarray:
    """Palm-plane normal from wrist / index-MCP / pinky-MCP (3D)."""
    a = lm[INDEX_MCP] - lm[WRIST]
    b = lm[PINKY_MCP] - lm[WRIST]
    n = np.cross(a, b)
    return _unit(n)


def _hand_features(lm: np.ndarray) -> dict:
    wrist = lm[WRIST]
    palm_center = 0.5 * (lm[MIDDLE_MCP] + lm[9 + 4])  # middle MCP + middle PIP-ish
    # Hand scale ~ wrist->middle-tip length; grows as hand approaches camera.
    scale = float(np.linalg.norm(lm[12][:2] - wrist[:2]))
    return {
        "wrist": wrist[:2].copy(),
        "center": palm_center[:2].copy(),
        "scale": max(scale, 1e-4),
        "normal": _palm_normal(lm),
        "landmarks": lm,
    }


class GestureEngine:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.state = IDLE
        self._pose_time = 0.0
        self._lost_time = 0.0
        self._charge_time = 0.0
        self._cooldown = 0.0
        self._power = 0.0
        self._intensity = 0.0
        self._center = (0.5, 0.5)
        # sliding windows for release detection (scale & wrist distance)
        self._scale_hist: list[tuple[float, float]] = []   # (t, scale)
        self._dist_hist: list[tuple[float, float]] = []    # (t, wrist dist)
        self._charge_start_dist: float | None = None
        self._t = 0.0

    # ------------------------------------------------------------------
    def _pose_score(self, feats: list[dict]) -> tuple[float, float, tuple]:
        """Return (facing_ok, wrist_dist, center_xy) for a 2-hand candidate pair."""
        if len(feats) != 2:
            return 0.0, 1.0, (0.5, 0.5)
        a, b = feats
        pa, pb = a["center"], b["center"]
        d_vec = _unit(pb - pa)
        dist = float(np.linalg.norm(pb - pa))

        # Palm planes must be roughly perpendicular to the line joining the
        # palms: |normal . axis| large for BOTH hands. This accepts palms
        # facing each other (the Kamehameha pose); palms both facing the camera
        # have normals ~parallel to the view axis and score near zero.
        na, nb = a["normal"], b["normal"]
        axis3 = _unit(np.array([d_vec[0], d_vec[1], 0.25]))
        align = min(abs(float(np.dot(na, axis3))), abs(float(np.dot(nb, axis3))))
        facing = align
        return facing, dist, ((pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2)

    # ------------------------------------------------------------------
    def _hist_min(self, hist: list[tuple[float, float]], window: float) -> float:
        vals = [v for t, v in hist if self._t - t <= window]
        return min(vals) if vals else float("inf")

    def _hist_max(self, hist: list[tuple[float, float]], window: float) -> float:
        vals = [v for t, v in hist if self._t - t <= window]
        return max(vals) if vals else float("-inf")

    # ------------------------------------------------------------------
    def update(self, hands: list[dict], dt: float) -> GestureOutput:
        self._t += dt
        out = GestureOutput(hands=hands)

        feats = [_hand_features(h["landmarks"]) for h in hands]
        facing, dist, center = self._pose_score(feats)

        mean_scale = float(np.mean([f["scale"] for f in feats])) if feats else 0.0
        self._scale_hist.append((self._t, mean_scale))
        self._dist_hist.append((self._t, dist))
        # keep ~1s of history
        while self._dist_hist and self._t - self._dist_hist[0][0] > 1.0:
            self._dist_hist.pop(0)
        while self._scale_hist and self._t - self._scale_hist[0][0] > 1.0:
            self._scale_hist.pop(0)

        # palms must be reasonably close for the charge pose to register
        pose_ok = (facing >= self.cfg.facing_threshold
                   and dist <= self.cfg.dist_far * 1.25)
        out.debug = {"facing": round(facing, 3), "dist": round(dist, 3),
                     "state": self.state, "scale": round(mean_scale, 4)}

        # ---- power from spacing ------------------------------------------------
        span = max(self.cfg.dist_far - self.cfg.dist_near, 1e-3)
        power = float(np.clip((self.cfg.dist_far - dist) / span, 0.0, 1.0))
        # hands must actually be reasonably close for meaningful charge
        if dist > self.cfg.dist_far * 1.4:
            power = 0.0

        # ---- state machine -----------------------------------------------------
        if self.state == COOLDOWN:
            self._cooldown -= dt
            if self._cooldown <= 0:
                self.state = IDLE

        if self.state == IDLE:
            if pose_ok and len(feats) == 2:
                self._pose_time += dt
                self._lost_time = 0.0
                if self._pose_time >= self.cfg.pose_hold_time and self._cooldown <= 0:
                    self.state = CHARGING
                    self._charge_time = 0.0
                    self._charge_start_dist = dist
            else:
                self._pose_time = 0.0

        elif self.state == CHARGING:
            if pose_ok and len(feats) == 2:
                self._lost_time = 0.0
                self._charge_time += dt
                # release detection
                release = self._detect_release(mean_scale, dist, out)
                if release:
                    out.released = release
                    self.state = COOLDOWN
                    self._cooldown = self.cfg.release_cooldown
                    self._charge_time = 0.0
                    self._intensity = 0.0
                    return out
            else:
                self._lost_time += dt
                if self._lost_time > self.cfg.pose_lost_time:
                    self.state = IDLE
                    self._charge_time = 0.0
                    self._intensity = 0.0
                    return out

        # ---- outputs ------------------------------------------------------------
        if self.state == CHARGING:
            charge_level = float(np.clip(self._charge_time / 1.4, 0.0, 1.0))
            # intensity grows with closeness and with sustained charge time
            target = float(np.clip(power * (0.45 + 0.55 * charge_level), 0.0, 1.0))
            self._intensity += (target - self._intensity) * min(1.0, dt * 10.0)
        else:
            charge_level = 0.0
            self._intensity *= max(0.0, 1.0 - dt * 6.0)  # quick decay

        self._power = power
        out.state = self.state
        out.power = power
        out.charge_level = charge_level if self.state == CHARGING else 0.0
        out.intensity = self._intensity
        out.center = center
        # sphere radius suggestion: bigger when hands are farther apart / charging hard
        out.radius_norm = 0.03 + 0.10 * self._intensity
        return out

    # ------------------------------------------------------------------
    def _detect_release(self, mean_scale: float, dist: float, out: GestureOutput) -> str | None:
        mode = self.cfg.release_mode
        window = 0.45
        fired = None

        if mode in ("push", "auto"):
            scale_min = self._hist_min(self._scale_hist, window)
            if (np.isfinite(scale_min) and scale_min > 1e-4
                    and mean_scale > scale_min * (1.0 + self.cfg.push_scale_delta)):
                fired = "push"

        if fired is None and mode in ("spread", "auto") and self._charge_start_dist is not None:
            dist_min = self._hist_min(self._dist_hist, window)
            if np.isfinite(dist_min) and dist > dist_min + self.cfg.spread_dist_delta \
                    and dist > self._charge_start_dist + self.cfg.spread_dist_delta * 0.5:
                fired = "spread"

        return fired

    def manual_release(self) -> None:
        """Force-release hook (spacebar). Only meaningful while charging."""
        if self.state == CHARGING:
            self.state = COOLDOWN
            self._cooldown = self.cfg.release_cooldown
            self._charge_time = 0.0
            self._intensity = 0.0
