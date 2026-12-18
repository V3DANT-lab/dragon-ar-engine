"""NumPy-driven particle pool with additive rendering."""
from __future__ import annotations

import cv2
import numpy as np


class ParticlePool:
    """Fixed-capacity particle pool. Positions in pixels.

    Each particle: pos(2), vel(2), life, max_life, size, shade (0=blue .. 1=white).
    """

    def __init__(self, capacity: int, seed: int = 0):
        self.capacity = capacity
        rng = np.random.default_rng(seed)
        self.rng = rng
        self.pos = np.zeros((capacity, 2), np.float32)
        self.vel = np.zeros((capacity, 2), np.float32)
        self.life = np.zeros(capacity, np.float32)
        self.max_life = np.ones(capacity, np.float32)
        self.size = np.zeros(capacity, np.float32)
        self.shade = np.zeros(capacity, np.float32)
        self._alive = np.zeros(capacity, bool)
        self._cursor = 0

    # ------------------------------------------------------------------
    def spawn(self, n: int, pos: np.ndarray, vel: np.ndarray,
              life: np.ndarray, size: np.ndarray, shade: np.ndarray) -> None:
        """Spawn n particles. Args broadcastable to (n,)."""
        n = int(n)
        if n <= 0:
            return
        pos = np.broadcast_to(np.asarray(pos, np.float32), (n, 2))
        vel = np.broadcast_to(np.asarray(vel, np.float32), (n, 2))
        life = np.broadcast_to(np.asarray(life, np.float32), (n,))
        size = np.broadcast_to(np.asarray(size, np.float32), (n,))
        shade = np.broadcast_to(np.asarray(shade, np.float32), (n,))
        idx = self._free_indices(n)
        m = min(n, len(idx))
        if m == 0:
            return
        self.pos[idx[:m]] = pos[:m]
        self.vel[idx[:m]] = vel[:m]
        self.life[idx[:m]] = life[:m]
        self.max_life[idx[:m]] = np.maximum(life[:m], 1e-3)
        self.size[idx[:m]] = size[:m]
        self.shade[idx[:m]] = shade[:m]
        self._alive[idx[:m]] = True

    def _free_indices(self, n: int) -> np.ndarray:
        free = np.flatnonzero(~self._alive)
        need = n - len(free)
        if need > 0:  # recycle oldest particles
            oldest = np.argsort(self.life)[:need]
            free = np.concatenate([free, oldest])
        return free[:n]

    # ------------------------------------------------------------------
    def update(self, dt: float, drag: float = 0.92) -> None:
        if not self._alive.any():
            return
        self.life -= dt
        dead = self.life <= 0
        self._alive &= ~dead
        if not self._alive.any():
            return
        self.vel *= drag
        self.pos += self.vel * dt * 60.0
        self.pos[dead] = -9999

    # ------------------------------------------------------------------
    def draw(self, overlay: np.ndarray, scale: float = 1.0) -> None:
        """Draw alive particles additively onto a BGR uint8 overlay."""
        alive = self._alive
        if not alive.any():
            return
        life_frac = self.life / self.max_life
        # blue -> cyan -> white as life progresses and shade rises
        for i in np.flatnonzero(alive):
            lf = float(np.clip(life_frac[i], 0, 1))
            bright = lf * (0.35 + 0.65 * float(self.shade[i]))
            s = max(1, int(self.size[i] * scale * (0.5 + 0.5 * lf)))
            t = float(self.shade[i])
            # BGR: deep blue -> azure -> white
            b = int(255 * min(1.0, 0.55 + 0.45 * t))
            g = int(255 * min(1.0, 0.15 + 0.85 * t) * bright)
            r = int(255 * min(1.0, 0.35 + 0.65 * t) * bright)
            cv2.circle(overlay, (int(self.pos[i, 0]), int(self.pos[i, 1])), s,
                       (b, g, r), -1, cv2.LINE_AA)

    # ------------------------------------------------------------------
    @property
    def alive_count(self) -> int:
        return int(self._alive.sum())
