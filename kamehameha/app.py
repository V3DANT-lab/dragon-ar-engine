"""Main application: camera loop, effect compositing, HUD."""
from __future__ import annotations

import os
import random
import time

import cv2
import numpy as np

from .config import Config
from .dialogue import Dialogue
from .effects import BeamBlast, Cinematic, EnergySphere
from .gestures import CHARGING, COOLDOWN, GestureEngine, GestureOutput, IDLE
from .tracker import HandTracker

WINDOW = "KAMEHAMEHA"


def _put_hud(frame: np.ndarray, out: GestureOutput, cfg: Config,
             fps: float, manual_hint: bool, voice_line: str = "") -> None:
    h, w = frame.shape[:2]
    # state label
    state_col = {IDLE: (200, 200, 200), CHARGING: (255, 200, 60),
                 "COOLDOWN": (120, 120, 120)}.get(out.state, (200, 200, 200))
    cv2.putText(frame, f"STATE: {out.state}", (16, 34),
                cv2.FONT_HERSHEY_SIMPLEX, 0.8, state_col, 2, cv2.LINE_AA)
    cv2.putText(frame, f"FPS {fps:.0f}", (16, 60),
                cv2.FONT_HERSHEY_SIMPLEX, 0.55, (180, 180, 180), 1, cv2.LINE_AA)

    # charge bar
    if out.state == CHARGING or out.intensity > 0.02:
        bw = int(w * 0.4)
        bx = (w - bw) // 2
        by = h - 46
        cv2.rectangle(frame, (bx, by), (bx + bw, by + 16), (40, 40, 40), -1)
        fill = int(bw * np.clip(out.intensity, 0, 1))
        col = (255, int(140 + 100 * (1 - out.intensity)), 40)
        cv2.rectangle(frame, (bx, by), (bx + fill, by + 16), col, -1)
        cv2.rectangle(frame, (bx, by), (bx + bw, by + 16), (120, 120, 120), 1)
        cv2.putText(frame, "CHARGING", (bx, by - 8),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, col, 1, cv2.LINE_AA)

    # spoken dialogue subtitle
    if voice_line:
        tw = cv2.getTextSize(voice_line, cv2.FONT_HERSHEY_SIMPLEX, 0.7, 2,
                             cv2.LINE_AA)[0][0]
        tx = (w - tw) // 2
        ty = h - 90
        cv2.putText(frame, voice_line, (tx + 2, ty + 2),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(frame, voice_line, (tx, ty),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (120, 220, 255), 2,
                    cv2.LINE_AA)

    # hints
    hint = "palms together = charge | push fwd / spread = release | SPACE = fire | Q = quit"
    cv2.putText(frame, hint, (16, h - 14),
                cv2.FONT_HERSHEY_SIMPLEX, 0.45, (160, 160, 160), 1, cv2.LINE_AA)

    if cfg.debug and out.debug:
        d = out.debug
        txt = f"facing={d.get('facing')} dist={d.get('dist')} scale={d.get('scale')}"
        cv2.putText(frame, txt, (w - 360, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 255), 1, cv2.LINE_AA)

    # hand landmarks
    for hand in out.hands:
        lm = hand["landmarks"]
        pts = np.array([[p[0] * w, p[1] * h] for p in lm], np.int32)
        for conn in HAND_EDGES:
            cv2.line(frame, tuple(pts[conn[0]]), tuple(pts[conn[1]]),
                     (0, 220, 120), 1, cv2.LINE_AA)
        cv2.circle(frame, tuple(pts[0]), 4, (0, 0, 255), -1, cv2.LINE_AA)


HAND_EDGES = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (17, 18), (18, 19), (19, 20),
    (0, 17),
]


class DemoSource:
    """Synthetic gesture timeline for demos/screenshots (no camera needed)."""

    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.t = 0.0
        self._phase_t = 0.0
        self._fired_cycle = -1

    def frame(self) -> np.ndarray:
        h, w = self.cfg.frame_height, self.cfg.frame_width
        # dark gradient backdrop
        yy = np.linspace(0, 1, h, dtype=np.float32)[:, None]
        xx = np.linspace(0, 1, w, dtype=np.float32)[None, :]
        bg = np.zeros((h, w, 3), np.float32)
        bg[..., 0] = 18 + 14 * yy
        bg[..., 1] = 16 + 10 * yy
        bg[..., 2] = 30 + 30 * (1 - yy) * xx
        # faint grid
        for x in range(0, w, 80):
            cv2.line(bg, (x, 0), (x, h), (8, 8, 14), 1)
        for y in range(0, h, 80):
            cv2.line(bg, (0, y), (w, y), (8, 8, 14), 1)
        return np.clip(bg, 0, 255).astype(np.uint8)

    def gesture(self, dt: float) -> GestureOutput:
        self.t += dt
        self._phase_t += dt
        out = GestureOutput()
        # cycle: idle 1.2s -> charge 2.2s -> release flash -> cooldown
        cycle = self._phase_t % 6.0
        cycle_idx = int(self._phase_t // 6.0)
        cx = 0.5 + 0.03 * np.sin(self.t * 0.7)
        cy = 0.46 + 0.02 * np.sin(self.t * 0.9)
        if cycle < 1.2:
            out.state = IDLE
        elif cycle < 3.4:
            out.state = CHARGING
            p = (cycle - 1.2) / 2.2
            out.power = p
            out.charge_level = p
            out.intensity = p * p
            out.center = (cx, cy)
            out.radius_norm = 0.03 + 0.10 * out.intensity
            if cycle >= 3.3 and self._fired_cycle != cycle_idx:
                self._fired_cycle = cycle_idx
                out.released = "push"
        elif cycle < 3.6:
            out.state = "COOLDOWN"
        else:
            out.state = IDLE
        return out


def _composite(frame: np.ndarray, sphere: EnergySphere, beam: BeamBlast,
               cine: Cinematic, frame_wh: tuple[int, int], quality: float) -> np.ndarray:
    h, w = frame_wh
    # motion blur against previous raw-ish frame handled by caller via cine.motion_blur

    overlay = np.zeros((h, w, 3), np.uint8)
    sphere.draw(overlay, frame_wh)
    beam.draw(overlay)

    glow = np.zeros((h, w, 3), np.float32)
    gs = sphere.glow_layer((h, w, 3)).astype(np.float32)
    gb = beam.glow_layer((h, w, 3)).astype(np.float32)
    glow += gs * (0.25 + 0.75 * sphere.intensity)
    glow += gb

    work = cv2.add(frame.astype(np.float32), overlay.astype(np.float32))
    work += glow * 0.9
    work = np.clip(work, 0, 255).astype(np.uint8)

    # bloom: blurred copy added back
    if cine.bloom > 0.01:
        blur = cv2.GaussianBlur(work, (0, 0), max(4.0, min(w, h) * 0.02))
        work = cv2.addWeighted(work, 1.0, blur, 0.55 * cine.bloom, 0)

    # exposure + flash
    if cine.exposure != 1.0 or cine.flash > 0.001:
        f = work.astype(np.float32)
        f *= cine.exposure
        if cine.flash > 0.001:
            f = f * (1.0 - 0.55 * cine.flash) + 235.0 * 0.55 * cine.flash
        work = np.clip(f, 0, 255).astype(np.uint8)

    return work


def run(cfg: Config) -> None:
    sphere = EnergySphere(max_particles=int(cfg.max_particles * 0.55))
    beam = BeamBlast(max_particles=int(cfg.max_particles * 0.45),
                     duration=cfg.beam_duration)
    cine = Cinematic()
    engine = GestureEngine(cfg)
    dialogue = Dialogue(enabled=cfg.voice)

    demo = DemoSource(cfg) if cfg.demo else None
    tracker = None if cfg.demo else HandTracker(max_hands=cfg.max_hands,
                                              min_confidence=cfg.min_detection_confidence)

    cap = None
    if not cfg.demo:
        cap = cv2.VideoCapture(cfg.camera_index)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, cfg.frame_width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, cfg.frame_height)
        if not cap.isOpened():
            raise RuntimeError(f"Cannot open camera {cfg.camera_index}")

    frame_wh = (cfg.frame_height, cfg.frame_width)
    quality = 1.0
    ema_dt = 1.0 / cfg.target_fps
    prev_frame: np.ndarray | None = None
    last_t = time.perf_counter()
    screenshot_saved = False
    frame_idx = 0
    last_hands: list = []
    prev_state = IDLE
    charge_full_said = False
    released_recently = False

    try:
        while True:
            now = time.perf_counter()
            dt = min(0.1, now - last_t)
            last_t = now
            ema_dt = ema_dt * 0.95 + dt * 0.05
            fps = 1.0 / max(ema_dt, 1e-3)

            # adaptive quality: degrade particle density if we can't hold ~24fps
            if ema_dt > 1.0 / 22.0:
                quality = max(0.4, quality - 0.01)
            elif ema_dt < 1.0 / 30.0:
                quality = min(1.0, quality + 0.005)

            # ---- input ------------------------------------------------------
            if demo is not None:
                raw = demo.frame()
                out = demo.gesture(dt)
            else:
                ok, raw = cap.read()
                if not ok:
                    print("[warn] camera read failed, retrying")
                    time.sleep(0.05)
                    continue
                raw = cv2.resize(raw, (cfg.frame_width, cfg.frame_height))
                if cfg.mirror:
                    raw = cv2.flip(raw, 1)
                if frame_idx % max(1, cfg.tracking_stride) == 0:
                    last_hands = tracker.detect(raw)
                out = engine.update(last_hands, dt)
            frame_idx += 1

            # ---- release handling -------------------------------------------
            manual_fire = False
            if demo is None:
                key = cv2.waitKey(1) & 0xFF
                if key in (ord('q'), 27):
                    break
                if key == ord(' '):
                    if out.state == CHARGING:
                        manual_fire = True
                        engine.manual_release()
                        out = GestureOutput(state="COOLDOWN", released="key",
                                            center=out.center, intensity=out.intensity,
                                            hands=out.hands, debug=out.debug)
                elif key == ord('c'):
                    beam.active = False
                    sphere.intensity = 0.0
            else:
                key = cv2.waitKey(1) & 0xFF if cfg.screenshot is None else -1
                if key in (ord('q'), 27):
                    break

            if out.released or manual_fire:
                if os.environ.get("KAMEHAMEHA_DEBUG"):
                    print(f"[fire] t~ released={out.released} center={out.center} "
                          f"intensity={out.intensity:.2f}")
                beam.fire(out.center, max(0.35, out.intensity), frame_wh)
                cine.trigger(max(0.4, out.intensity))
                dialogue.say_release(max(out.intensity, 0.35))
                released_recently = True
                sphere.intensity = 0.0
                sphere.orbiters.clear()
                sphere.arcs.clear()

            # ---- dialogue triggers ------------------------------------------
            if dialogue.enabled:
                if out.state == CHARGING and prev_state != CHARGING:
                    dialogue.say("charge_start")
                    charge_full_said = False
                elif (out.state == CHARGING and not charge_full_said
                      and out.charge_level >= 0.98):
                    dialogue.say("charge_full")
                    charge_full_said = True
                elif (out.state == IDLE and prev_state == COOLDOWN
                      and released_recently):
                    if random.random() < 0.6:
                        dialogue.say("victory")
                    released_recently = False
                prev_state = out.state

            # ---- update effects ----------------------------------------------
            if out.state == CHARGING:
                sphere.intensity += (out.intensity - sphere.intensity) * min(1.0, dt * 8.0)
            else:
                sphere.intensity *= max(0.0, 1.0 - dt * 5.0)
            sphere.update(dt, sphere.intensity, out.center, frame_wh, quality)

            beam.update(dt, frame_wh)
            shake_dx, shake_dy = cine.update(dt)

            # motion blur: blend with previous composited-ish frame
            work_frame = raw
            if cine.motion_blur > 0.01 and prev_frame is not None:
                a = 0.45 * cine.motion_blur
                work_frame = cv2.addWeighted(raw, 1 - a, prev_frame, a, 0)

            comp = _composite(work_frame, sphere, beam, cine, frame_wh, quality)

            # screen shake via affine shift
            if abs(shake_dx) > 0.4 or abs(shake_dy) > 0.4:
                M = np.float32([[1, 0, shake_dx], [0, 1, shake_dy]])
                comp = cv2.warpAffine(comp, M, (cfg.frame_width, cfg.frame_height),
                                      borderMode=cv2.BORDER_REPLICATE)

            prev_frame = comp.copy()
            _put_hud(comp, out, cfg, fps, manual_fire, dialogue.update_hud_text())

            # ---- output -------------------------------------------------------
            if cfg.screenshot and not screenshot_saved and demo is not None \
                    and demo.t >= cfg.screenshot_time:
                if os.environ.get("KAMEHAMEHA_DEBUG"):
                    print(f"[shot] beam.active={beam.active} life={beam.life:.2f} "
                          f"prog={1-beam.life/beam.duration:.2f}")
                cv2.imwrite(cfg.screenshot, comp)
                print(f"[screenshot] saved {cfg.screenshot} at t={demo.t:.2f}s")
                screenshot_saved = True
                break

            if os.environ.get("KAMEHAMEHA_HEADLESS"):
                continue
            try:
                cv2.imshow(WINDOW, comp)
                if cv2.getWindowProperty(WINDOW, cv2.WND_PROP_VISIBLE) < 1:
                    break
            except cv2.error:
                break
    finally:
        if cap is not None:
            cap.release()
        if tracker is not None:
            tracker.close()
        dialogue.close()
        cv2.destroyAllWindows()
