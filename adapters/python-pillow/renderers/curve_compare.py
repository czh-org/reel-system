"""双曲线对比。对照线先画完，主色曲线后画，面积和峰值都留在画面里。"""

from __future__ import annotations

import numpy as np

from core.canvas import Canvas, View
from core.theme import Theme
from renderers.common import content_view, legend, span
from renderers.grid import PILL, STROKE, STROKE_BOLD


def _monotone(xs: np.ndarray, ys: np.ndarray, samples: int = 80):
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
        t2, t3 = t * t, t * t * t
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
    out_x = [float(xs[0])]
    out_y = [float(ys[0])]
    for index in range(1, len(xs)):
        if xs[index] <= cutoff:
            out_x.append(float(xs[index]))
            out_y.append(float(ys[index]))
            continue
        width = xs[index] - xs[index - 1]
        t = 0 if width == 0 else (cutoff - xs[index - 1]) / width
        out_x.append(float(xs[index - 1] + width * t))
        out_y.append(float(ys[index - 1] + (ys[index] - ys[index - 1]) * t))
        break
    return out_x, out_y


def render(canvas: Canvas, theme: Theme, params: dict, elapsed: float, duration: float) -> None:
    view = content_view(canvas, theme, params.get("title") or "")
    progress = 0 if duration <= 0 else elapsed / duration
    series = params["series"]
    hero = next((index for index, item in enumerate(series) if item["color"] == "primary"), len(series) - 1)
    legend(canvas, theme, view.x, view.y, [(item["color"], item["name"]) for item in series])
    footer = canvas.role_block("body") + canvas.space("lg")
    plot = View(view.x + canvas.space("xs"), view.y + canvas.space("xl"), view.w - canvas.space("sm"), max(80, view.h - canvas.space("2xl") - footer))
    for frac in (0.25, 0.5, 0.75):
        y = plot.bottom - plot.h * frac
        canvas.line((plot.x, y), (plot.right, y), theme.rgb("grid"), canvas.px(STROKE))
    canvas.line((plot.x, plot.bottom), (plot.right, plot.bottom), theme.rgb("ink"), canvas.px(STROKE))
    windows = ((0.02, 0.5), (0.28, 0.82))
    drawn = []
    for index, item in enumerate(series):
        count = len(item["points"])
        xs = np.linspace(plot.x, plot.right, count)
        ys = plot.bottom - (np.asarray(item["points"], dtype=float) / 100) * plot.h * 0.92
        sx, sy = _monotone(xs, ys)
        reveal = span(progress, *windows[min(index, 1)], "eio")
        drawn.append((index, item, *_clip(sx, sy, reveal), reveal))
    for index, item, xs, ys, _reveal in drawn:
        if index == hero and len(xs) >= 2:
            canvas.polygon([(xs[0], plot.bottom), *zip(xs, ys), (xs[-1], plot.bottom)], theme.rgba("primarySoft", 0.9))
    for index, item, xs, ys, _reveal in drawn:
        if index == hero or len(xs) < 2:
            continue
        canvas.polyline(list(zip(xs, ys)), theme.rgb(item["color"]), canvas.px(STROKE_BOLD))
    for index, item, xs, ys, reveal in drawn:
        if index != hero or len(xs) < 2:
            continue
        canvas.polyline(list(zip(xs, ys)), theme.rgb(item["color"]), canvas.px(STROKE_BOLD))
        if reveal > 0.9 and item.get("peakLabel"):
            peak = min(range(len(ys)), key=lambda i: ys[i])
            canvas.glow_circle(xs[peak], ys[peak], canvas.space("md"), theme.rgb(item["color"]), 0.4)
            canvas.circle(xs[peak], ys[peak], canvas.space("xs"), theme.rgba(item["color"]))
            canvas.draw_text(item["peakLabel"], (xs[peak], ys[peak] - canvas.space("lg")), role="label", color=theme.rgb(item["color"]), anchor="mb")
    if params.get("xLabel"):
        canvas.draw_text(params["xLabel"], (plot.cx, view.bottom - canvas.space("xs")), role="caption", color=theme.rgb("sub"), anchor="mb")
    if params.get("areaLabel") and progress > 0.62:
        label = params["areaLabel"]
        tw = canvas.space("lg") * max(2, len(label))
        pill_w = min(view.w * 0.72, tw + canvas.space("xl"))
        pill_h = canvas.px(PILL)
        x = view.cx - pill_w / 2
        y = view.bottom - pill_h - canvas.space("xs")
        canvas.pill((x, y, pill_w, pill_h), theme.rgba("ink"))
        canvas.draw_text(label, (view.cx, y + pill_h / 2), role="body", color=canvas.text_on(theme.rgb("ink")), anchor="mm")
