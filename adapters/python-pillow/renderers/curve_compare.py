"""双曲线对比。只强调后出现、颜色为主色的那一条。"""

from __future__ import annotations

import numpy as np

from core.canvas import Canvas, View
from core.theme import Theme
from renderers.common import content_view, legend, span


def _monotone(xs: np.ndarray, ys: np.ndarray, samples: int = 72):
    n = len(xs)
    if n < 3:
        t = np.linspace(0, 1, samples)
        return xs[0] + (xs[-1] - xs[0]) * t, ys[0] + (ys[-1] - ys[0]) * t
    dx = np.diff(xs)
    slope = np.divide(np.diff(ys), dx, out=np.zeros(n - 1), where=dx != 0)
    tangent = np.zeros(n)
    tangent[0] = slope[0]
    tangent[-1] = slope[-1]
    for index in range(1, n - 1):
        if slope[index - 1] * slope[index] <= 0:
            tangent[index] = 0
        else:
            tangent[index] = (slope[index - 1] + slope[index]) / 2
    for index in range(n - 1):
        if slope[index] == 0:
            tangent[index] = 0
            tangent[index + 1] = 0
            continue
        a = tangent[index] / slope[index]
        b = tangent[index + 1] / slope[index]
        magnitude = a * a + b * b
        if magnitude > 9:
            scale = 3 / np.sqrt(magnitude)
            tangent[index] = scale * a * slope[index]
            tangent[index + 1] = scale * b * slope[index]
    out_x = np.linspace(xs[0], xs[-1], samples)
    out_y = np.empty(samples)
    seg = 0
    for index, x in enumerate(out_x):
        while seg < n - 2 and x > xs[seg + 1]:
            seg += 1
        span_x = xs[seg + 1] - xs[seg]
        t = 0 if span_x == 0 else (x - xs[seg]) / span_x
        t2 = t * t
        t3 = t2 * t
        out_y[index] = (
            (2 * t3 - 3 * t2 + 1) * ys[seg]
            + (t3 - 2 * t2 + t) * span_x * tangent[seg]
            + (-2 * t3 + 3 * t2) * ys[seg + 1]
            + (t3 - t2) * span_x * tangent[seg + 1]
        )
    return out_x, out_y


def _clip(xs, ys, reveal: float):
    if reveal <= 0 or len(xs) < 2:
        return [], []
    if reveal >= 0.999:
        return list(xs), list(ys)
    cutoff = xs[0] + (xs[-1] - xs[0]) * reveal
    out_x = [xs[0]]
    out_y = [ys[0]]
    for index in range(1, len(xs)):
        if xs[index] <= cutoff:
            out_x.append(xs[index])
            out_y.append(ys[index])
            continue
        width = xs[index] - xs[index - 1]
        t = 0 if width == 0 else (cutoff - xs[index - 1]) / width
        out_x.append(xs[index - 1] + width * t)
        out_y.append(ys[index - 1] + (ys[index] - ys[index - 1]) * t)
        break
    return out_x, out_y


def render(canvas: Canvas, theme: Theme, params: dict, elapsed: float, duration: float) -> None:
    view = content_view(canvas, theme, params.get("title") or "")
    progress = 0 if duration <= 0 else elapsed / duration
    series = params["series"]
    hero = next((index for index, item in enumerate(series) if item["color"] == "primary"), len(series) - 1)
    legend(canvas, theme, view.x, view.y, [(item["color"], item["name"]) for item in series])
    caption_h = canvas.role_block("label")
    plot = View(view.x, view.y + canvas.px(36), view.w, max(1, view.h - canvas.px(36) - caption_h - canvas.px(8)))
    for frac, color, width in ((0.0, "ink", 1.6), (0.5, "grid", 1.0), (1.0, "grid", 1.0)):
        y = plot.bottom - plot.h * frac
        canvas.line((plot.x, y), (plot.right, y), theme.rgb(color), canvas.px(width))
    windows = ((0.02, 0.56), (0.30, 0.88))
    drawn = []
    for index, item in enumerate(series):
        count = len(item["points"])
        xs = np.linspace(plot.x, plot.right, count)
        ys = plot.bottom - (np.asarray(item["points"], dtype=float) / 100) * plot.h
        sx, sy = _monotone(xs, ys)
        reveal = span(progress, *windows[min(index, 1)], "eio")
        drawn.append((index, item, *_clip(sx, sy, reveal)))
    for index, item, xs, ys in drawn:
        if index == hero and len(xs) >= 2:
            canvas.polygon([(xs[0], plot.bottom), *zip(xs, ys), (xs[-1], plot.bottom)], theme.rgba("primarySoft", 0.7))
    for index, item, xs, ys in drawn:
        if index == hero or len(xs) < 2:
            continue
        canvas.polyline(list(zip(xs, ys)), theme.rgb(item["color"]), canvas.px(3.2))
    for index, item, xs, ys in drawn:
        if index != hero or len(xs) < 2:
            continue
        canvas.polyline(list(zip(xs, ys)), theme.rgb(item["color"]), canvas.px(3.6))
        if span(progress, *windows[min(index, 1)], "eio") > 0.92 and item.get("peakLabel"):
            peak = min(range(len(ys)), key=lambda i: ys[i])
            canvas.glow_circle(xs[peak], ys[peak], canvas.px(14), theme.rgb(item["color"]), 0.38)
            canvas.circle(xs[peak], ys[peak], canvas.px(5.5), theme.rgba(item["color"]))
            canvas.draw_text(
                item["peakLabel"],
                (xs[peak], ys[peak] - canvas.px(14)),
                role="caption",
                color=theme.rgb(item["color"]),
                anchor="mb",
            )
    if params.get("xLabel"):
        canvas.draw_text(params["xLabel"], (plot.cx, view.bottom), role="label", color=theme.rgb("sub"), anchor="mb")
    if params.get("areaLabel") and progress > 0.72:
        canvas.draw_text(
            params["areaLabel"],
            (plot.right, plot.bottom - canvas.px(10)),
            role="caption",
            color=theme.rgb("ink"),
            anchor="rb",
        )
