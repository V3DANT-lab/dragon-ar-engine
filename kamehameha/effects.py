"""Energy sphere (charge ball) and beam blast effects."""
from __future__ import annotations

import cv2
import numpy as np

from .particles import ParticlePool

BLUE = (255, 60, 0)        # BGR deep blue
AZURE = (255, 170, 60)     # BGR cyan-blue
WHITE = (255, 255, 255)


def _jitter_polyline(rng: np.random.Generator, cx: float, cy: float,
                     r0: float, r1: float, angle: float, segs: int = 5) -> np.ndarray:
    """Jagged radial arc for electric arcs."""
    pts = []
    for i in range(segs + 1):
        t = i / segs
        r = r0 + (r1 - r0) * t
        a = angle + rng.normal(0, 0.12) * (1 if i not in (0, segs) else 0)
        rr = r + (rng.normal(0, r0 * 0.12) if 0 < i < segs else 0)
        pts.append((cx + rr * np.cos(a), cy + rr * np.sin(a)))
    return np.asarray(pts, np.int32)


class EnergySphere:
    """The charging energy ball between the palms."""

    def __init__(self, max_particles: int = 500):
        self.pool = ParticlePool(max_particles, seed=1)
        self.rng = np.random.default_rng(2)
        self.orbiters: list[dict] = []
        self.arcs: list[np.ndarray] = []
        self.rings: list[dict] = []          # shockwave rings {r, vr, alpha}
        self._arc_timer = 0.0
        self._ring_timer = 0.0
        self.t = 0.0
        self.intensity = 0.0

    # ------------------------------------------------------------------
    def update(self, dt: float, intensity: float, center: tuple[float, float],
               frame_wh: tuple[int, int], quality: float = 1.0) -> None:
        self.t += dt
        h, w = frame_wh
        cx, cy = int(center[0] * w), int(center[1] * h)
        base_r = (0.03 + 0.11 * intensity) * min(w, h)
        flicker = 0.9 + 0.1 * np.sin(self.t * 47.0) * np.sin(self.t * 31.0)
        R = base_r * flicker

        # --- orbiting particles -------------------------------------------------
        target = int((30 + 220 * intensity) * quality)
        while len(self.orbiters) < target:
            self.orbiters.append({
                "ang": self.rng.uniform(0, 2 * np.pi),
                "rad": self.rng.uniform(0.55, 1.15),
                "speed": self.rng.uniform(1.5, 5.0) * self.rng.choice([-1, 1]),
                "size": self.rng.uniform(1.5, 3.5),
                "tilt": self.rng.uniform(-0.6, 0.6),
            })
        self.orbiters = self.orbiters[:target]

        spawn_n = int(90 * intensity * quality * dt * 60 / 60)  # ~per second scaled
        if spawn_n > 0 and intensity > 0.05:
            ang = self.rng.uniform(0, 2 * np.pi, spawn_n)
            rad = self.rng.uniform(R * 0.7, R * 1.4, spawn_n)
            px = cx + rad * np.cos(ang)
            py = cy + rad * np.sin(ang) * 0.9
            vx = -np.sin(ang) * self.rng.uniform(20, 90, spawn_n)
            vy = np.cos(ang) * self.rng.uniform(20, 90, spawn_n)
            life = self.rng.uniform(0.25, 0.7, spawn_n)
            size = self.rng.uniform(1.0, 2.8, spawn_n)
            shade = self.rng.uniform(0.4, 1.0, spawn_n)
            self.pool.spawn(spawn_n, np.stack([px, py], 1),
                            np.stack([vx, vy], 1), life, size, shade)

        for o in self.orbiters:
            o["ang"] += o["speed"] * dt * (0.6 + intensity)

        # --- electric arcs --------------------------------------------------------
        self._arc_timer -= dt
        if self._arc_timer <= 0 and intensity > 0.15:
            self._arc_timer = self.rng.uniform(0.04, 0.12) / max(intensity, 0.2)
            n_arcs = int(2 + 6 * intensity * quality)
            for _ in range(n_arcs):
                a = self.rng.uniform(0, 2 * np.pi)
                self.arcs.append(_jitter_polyline(
                    self.rng, float(cx), float(cy),
                    R * self.rng.uniform(0.75, 1.0),
                    R * self.rng.uniform(1.15, 1.9), a))
        self.arcs = self.arcs[-40:]

        # --- shockwave rings ------------------------------------------------------
        self._ring_timer -= dt
        if self._ring_timer <= 0 and intensity > 0.4:
            self._ring_timer = self.rng.uniform(0.35, 0.7)
            self.rings.append({"r": R * 0.8, "vr": R * self.rng.uniform(2.0, 3.2),
                               "alpha": 0.8, "w": max(1, int(R * 0.04))})
        for ring in self.rings:
            ring["r"] += ring["vr"] * dt
            ring["alpha"] -= dt * 1.6
            ring["vr"] *= 0.985
        self.rings = [r for r in self.rings if r["alpha"] > 0]

        self.pool.update(dt, drag=0.90)
        self.intensity = intensity
        # stash draw params for draw()
        self._draw_params = (cx, cy, R, intensity)

    # ------------------------------------------------------------------
    def draw(self, overlay: np.ndarray, frame_wh: tuple[int, int]) -> None:
        if not hasattr(self, "_draw_params"):
            return
        cx, cy, R, intensity = self._draw_params
        if intensity <= 0.01 or R <= 1:
            return

        # energy body: layered discs for a volumetric feel (soft outer glow is
        # supplied separately by glow_layer() so it can be blurred)
        for frac, col in [(1.05, BLUE), (0.8, AZURE)]:
            cv2.circle(overlay, (cx, cy), max(1, int(R * frac)), col, -1, cv2.LINE_AA)

        # orbiting particles
        for o in self.orbiters:
            px = cx + R * o["rad"] * np.cos(o["ang"])
            py = cy + R * o["rad"] * np.sin(o["ang"]) * 0.85 + R * 0.15 * np.sin(o["ang"] * 2)
            s = max(1, int(o["size"] * (0.6 + intensity)))
            cv2.circle(overlay, (int(px), int(py)), s, AZURE, -1, cv2.LINE_AA)

        # electric arcs
        for arc in self.arcs:
            cv2.polylines(overlay, [arc], False, (230, 240, 255), 1, cv2.LINE_AA)

        # white-hot core
        core_r = R * (0.38 + 0.08 * np.sin(self.t * 39.0))
        cv2.circle(overlay, (cx, cy), max(1, int(core_r)), WHITE, -1, cv2.LINE_AA)
        cv2.circle(overlay, (cx, cy), max(1, int(core_r * 0.55)), (255, 255, 255), -1, cv2.LINE_AA)

        # shockwave rings
        for ring in self.rings:
            a = int(220 * ring["alpha"])
            cv2.circle(overlay, (cx, cy), max(1, int(ring["r"])),
                       (a // 2, a, a), max(1, ring["w"]), cv2.LINE_AA)

        # ambient particle pool
        self.pool.draw(overlay)

    # ------------------------------------------------------------------
    def glow_layer(self, shape: tuple[int, int]) -> np.ndarray:
        """Soft radial glow rendered on its own layer (blurred later)."""
        if not hasattr(self, "_draw_params"):
            return np.zeros(shape, np.uint8)
        cx, cy, R, intensity = self._draw_params
        layer = np.zeros(shape, np.uint8)
        if intensity <= 0.01 or R <= 1:
            return layer
        for frac, col in [(2.8, BLUE), (2.0, AZURE), (1.3, AZURE)]:
            cv2.circle(layer, (cx, cy), max(1, int(R * frac)), col, -1, cv2.LINE_AA)
        blur = cv2.GaussianBlur(layer, (0, 0), R * 0.35 + 1).astype(np.float32)
        return np.clip(blur * intensity * 0.8, 0, 255).astype(np.uint8)


class BeamBlast:
    """Beam fired toward the camera: radial burst of layered energy."""

    def __init__(self, max_particles: int = 500, duration: float = 1.7):
        self.pool = ParticlePool(max_particles, seed=7)
        self.rng = np.random.default_rng(11)
        self.duration = duration
        self.life = 0.0
        self.active = False
        self.origin = (0.5, 0.5)
        self.intensity = 1.0
        self.streaks: list[dict] = []
        self.rings: list[dict] = []
        self._spawn_acc = 0.0

    # ------------------------------------------------------------------
    def fire(self, origin_norm: tuple[float, float], intensity: float,
             frame_wh: tuple[int, int]) -> None:
        h, w = frame_wh
        self.origin = origin_norm
        self.intensity = max(0.2, intensity)
        self.life = self.duration
        self.active = True
        cx, cy = int(origin_norm[0] * w), int(origin_norm[1] * h)
        reach = float(np.hypot(w, h)) * 0.75

        # radial streaks shooting outward
        n_streaks = int(46 * self.intensity)
        for _ in range(n_streaks):
            a = self.rng.uniform(0, 2 * np.pi)
            self.streaks.append({
                "ang": a,
                "len": self.rng.uniform(0.25, 1.0) * reach,
                "w": self.rng.uniform(1.5, 5.0),
                "speed": self.rng.uniform(0.7, 1.6),
                "col": self.rng.choice([BLUE, AZURE, (220, 235, 255)]),
                "phase": self.rng.uniform(0, 2 * np.pi),
            })
        self.rings = [
            {"r": 10.0, "vr": reach * 0.9, "alpha": 1.0, "w": 6.0},
            {"r": 4.0, "vr": reach * 1.25, "alpha": 0.9, "w": 3.0},
        ]
        # initial particle burst
        n = int(220 * self.intensity)
        ang = self.rng.uniform(0, 2 * np.pi, n)
        spd = self.rng.uniform(6.0, 26.0, n) * (w / 960.0)
        vel = np.stack([np.cos(ang) * spd, np.sin(ang) * spd], 1)
        pos = np.tile(np.array([cx, cy], np.float32), (n, 1))
        life = self.rng.uniform(0.4, 1.3, n)
        size = self.rng.uniform(1.5, 4.0, n)
        shade = self.rng.uniform(0.5, 1.0, n)
        self.pool.spawn(n, pos, vel, life, size, shade)
        self._draw_params = (cx, cy)

    # ------------------------------------------------------------------
    def update(self, dt: float, frame_wh: tuple[int, int]) -> None:
        if not self.active:
            return
        self.life -= dt
        if self.life <= 0:
            self.active = False
            return
        h, w = frame_wh
        reach = float(np.hypot(w, h)) * 0.8
        prog = 1.0 - self.life / self.duration          # 0..1
        fade_start = 1.0 - 0.45
        self._fade = 1.0 if prog < fade_start else max(0.0, (1.0 - prog) / 0.45)

        for s in self.streaks:
            s["len"] = min(s["len"] + reach * s["speed"] * dt * 0.6,
                           reach * (0.9 + 0.5 * s["speed"]))
        for ring in self.rings:
            ring["r"] += ring["vr"] * dt
            ring["alpha"] -= dt * 0.9
        self.rings = [r for r in self.rings if r["alpha"] > 0]

        # continuous particle stream while bright
        self._spawn_acc += dt * 260 * self.intensity * self._fade
        n = int(self._spawn_acc)
        if n > 0:
            self._spawn_acc -= n
            cx, cy = self._draw_params
            ang = self.rng.uniform(0, 2 * np.pi, n)
            spd = self.rng.uniform(4.0, 18.0, n) * (w / 960.0)
            vel = np.stack([np.cos(ang) * spd, np.sin(ang) * spd], 1)
            pos = np.tile(np.array([cx, cy], np.float32), (n, 1))
            life = self.rng.uniform(0.3, 0.9, n)
            size = self.rng.uniform(1.0, 3.0, n)
            shade = self.rng.uniform(0.4, 1.0, n)
            self.pool.spawn(n, pos, vel, life, size, shade)
        self.pool.update(dt, drag=0.94)

    # ------------------------------------------------------------------
    def draw(self, overlay: np.ndarray) -> None:
        if not self.active or not hasattr(self, "_draw_params"):
            return
        cx, cy = self._draw_params
        fade = getattr(self, "_fade", 1.0)
        prog = 1.0 - self.life / self.duration
        # white-hot core that shrinks as beam fades
        core_r = max(2.0, (60.0 - 40.0 * prog) * self.intensity * fade)
        cv2.circle(overlay, (cx, cy), int(core_r * 1.6), (200, 220, 255), -1, cv2.LINE_AA)
        cv2.circle(overlay, (cx, cy), int(core_r), WHITE, -1, cv2.LINE_AA)

        # expanding energy disc: beam "coming at camera" fills the view
        h, w = overlay.shape[:2]
        disc_r = min(h, w) * (0.15 + 0.75 * min(1.0, prog * 1.8))
        a = int(70 * fade * self.intensity)
        cv2.circle(overlay, (cx, cy), int(disc_r), (a // 3, a // 2, a), -1, cv2.LINE_AA)

        # radial streaks
        for s in self.streaks:
            flick = 0.6 + 0.4 * np.sin(self.life * 30 + s["phase"])
            alpha = int(200 * fade * flick)
            col = tuple(min(255, int(c * fade * self.intensity + alpha * 0.3)) for c in s["col"])
            x2 = int(cx + s["len"] * np.cos(s["ang"]))
            y2 = int(cy + s["len"] * np.sin(s["ang"]))
            cv2.line(overlay, (cx, cy), (x2, y2), col, max(1, int(s["w"] * fade)), cv2.LINE_AA)

        for ring in self.rings:
            a = int(230 * ring["alpha"] * fade)
            cv2.circle(overlay, (cx, cy), max(1, int(ring["r"])),
                       (a // 2, a, a), max(1, int(ring["w"] * fade)), cv2.LINE_AA)

        self.pool.draw(overlay)

    # ------------------------------------------------------------------
    def glow_layer(self, shape: tuple[int, int]) -> np.ndarray:
        if not self.active or not hasattr(self, "_draw_params"):
            return np.zeros(shape, np.uint8)
        cx, cy = self._draw_params
        fade = getattr(self, "_fade", 1.0)
        h, w = shape[:2]
        layer = np.zeros(shape, np.uint8)
        prog = 1.0 - self.life / self.duration
        disc_r = min(h, w) * (0.2 + 0.9 * min(1.0, prog * 1.8))
        cv2.circle(layer, (cx, cy), int(disc_r), AZURE, -1, cv2.LINE_AA)
        core_r = max(2.0, (90.0 - 50.0 * prog) * self.intensity)
        cv2.circle(layer, (cx, cy), int(core_r), (255, 255, 255), -1, cv2.LINE_AA)
        blur = cv2.GaussianBlur(layer, (0, 0), min(40.0, max(8.0, disc_r * 0.12))).astype(np.float32)
        return np.clip(blur * fade * self.intensity * 0.9, 0, 255).astype(np.uint8)


class Cinematic:
    """Screen shake, flash, bloom, exposure, motion blur driver."""

    def __init__(self):
        self.t = 0.0
        self.shake_amp = 0.0
        self.flash = 0.0
        self.bloom = 0.0
        self.exposure = 1.0
        self.motion_blur = 0.0
        self._rng = np.random.default_rng(3)
        self._prev_offset = (0.0, 0.0)

    def trigger(self, intensity: float) -> None:
        self.shake_amp = 26.0 * intensity
        self.flash = min(1.0, 0.55 + 0.45 * intensity)
        self.bloom = min(1.0, 0.5 + 0.5 * intensity)
        self.exposure = 1.0 + 0.9 * intensity
        self.motion_blur = 1.0

    def update(self, dt: float) -> tuple[float, float]:
        self.t += dt
        # shake: damped random walk
        if self.shake_amp > 0.3:
            self.shake_amp *= np.exp(-dt * 5.5)
            dx = self._rng.uniform(-1, 1) * self.shake_amp
            dy = self._rng.uniform(-1, 1) * self.shake_amp
        else:
            dx = dy = 0.0
            self.shake_amp = 0.0
        self._prev_offset = (dx, dy)

        self.flash = max(0.0, self.flash - dt * 2.8)
        self.bloom = max(0.0, self.bloom - dt * 1.4)
        self.exposure += (1.0 - self.exposure) * min(1.0, dt * 3.0)
        self.motion_blur = max(0.0, self.motion_blur - dt * 1.1)
        return dx, dy

    @property
    def shake_offset(self) -> tuple[float, float]:
        return self._prev_offset
