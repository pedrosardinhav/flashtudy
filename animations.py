from __future__ import annotations

from collections.abc import Callable
from typing import Any

FPS = 60
FRAME_MS = max(1, 1000 // FPS)


def ease_out_cubic(t: float) -> float:
    return 1 - (1 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    if t < 0.5:
        return 4 * t * t * t
    return 1 - (-2 * t + 2) ** 3 / 2


def ease_out_back(t: float) -> float:
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def hex_to_rgb(color: str) -> tuple[int, int, int]:
    value = color.lstrip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def rgb_to_hex(r: float, g: float, b: float) -> str:
    return f"#{int(r):02x}{int(g):02x}{int(b):02x}"


def lerp_color(from_color: str, to_color: str, t: float) -> str:
    r1, g1, b1 = hex_to_rgb(from_color)
    r2, g2, b2 = hex_to_rgb(to_color)
    return rgb_to_hex(lerp(r1, r2, t), lerp(g1, g2, t), lerp(b1, b2, t))


def readable_text_color(bg_color: str, *, light: str = "#ffffff", dark: str = "#1f2430") -> str:
    """Pick white or dark text depending on how light the background is."""
    r, g, b = hex_to_rgb(bg_color)
    luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255
    return dark if luminance > 0.62 else light


class AnimationRunner:
    def __init__(self, widget: Any) -> None:
        self.widget = widget
        self._jobs: dict[str, str | None] = {}

    def cancel(self, key: str = "default") -> None:
        job = self._jobs.get(key)
        if job:
            self.widget.after_cancel(job)
            self._jobs[key] = None

    def cancel_all(self) -> None:
        for key in list(self._jobs):
            self.cancel(key)

    def run(
        self,
        duration_ms: int,
        easing: Callable[[float], float],
        on_update: Callable[[float], None],
        on_complete: Callable[[], None] | None = None,
        key: str = "default",
    ) -> None:
        self.cancel(key)
        total_frames = max(1, int(duration_ms / FRAME_MS))
        state = {"frame": 0}

        def step() -> None:
            state["frame"] += 1
            t = min(1.0, state["frame"] / total_frames)
            on_update(easing(t))
            if state["frame"] < total_frames:
                self._jobs[key] = self.widget.after(FRAME_MS, step)
            else:
                self._jobs[key] = None
                if on_complete:
                    on_complete()

        step()

    def animate_bar(
        self,
        canvas: Any,
        target_width: float,
        *,
        width: float,
        height: float,
        bg_color: str,
        fill_color: str,
        key: str,
        duration_ms: int = 420,
    ) -> None:
        current = getattr(canvas, "_anim_fill_width", 0.0)

        def on_update(t: float) -> None:
            value = lerp(current, target_width, t)
            canvas._anim_fill_width = value
            canvas.delete("all")
            canvas.create_rectangle(0, 0, width, height, fill=bg_color, outline="")
            if value > 0.5:
                canvas.create_rectangle(0, 0, value, height, fill=fill_color, outline="")

        self.run(duration_ms, ease_out_cubic, on_update, key=key)