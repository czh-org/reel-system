"""粒子占比。内圈是被包住的一份，外圈是还在外面的一份。"""

from __future__ import annotations

import numpy as np

from core.canvas import Canvas, lerp, lerp_rgb
from core.theme import Theme
from renderers.common import content_view, span


def render(canvas: Canvas, theme: Theme, params: dict, elapsed: float, duration: float) -> None:
    view = content_view(canvas, theme, params.get("title") or "")
    progress = span(0 if duration <= 0 else elapsed / duration, 0.08, 0.78, "eio")
    before, after = params["before"], params["after"]
    ratio = lerp(before["ratio"], after["ratio"], progress)
    total = int(params["total"])
    wrapped = int(round(ratio * total))
    footer = canvas.role_block("numeral") + canvas.role_block("caption") + canvas.px(28)
    field = view.h - footer
    radius = min(view.w, field) * 0.38
    cx, cy = view.cx, view.y + field * 0.5
    canvas.circle(cx, cy, radius, theme.rgba("tint"), outline=theme.rgb("grid"), width=canvas.px(1.5))
    index = np.arange(total)
    dist = np.sqrt((index + 0.5) / total) * radius * 0.86
    theta = index * np.pi * (3 - np.sqrt(5))
    xs = cx + dist * np.cos(theta)
    ys = cy + dist * np.sin(theta)
    dot = canvas.px(7)
    free_color = theme.rgb("neutral")
    hot = lerp_rgb(theme.rgb(before["color"]), theme.rgb(after["color"]), progress)
    for i in range(total):
        color = hot if i < wrapped else free_color
        canvas.circle(float(xs[i]), float(ys[i]), dot, (*color, 255))
    if wrapped:
        ring = float(dist[wrapped - 1]) + dot * 1.8
        canvas.circle(cx, cy, ring, outline=theme.rgb(after["color"]), width=canvas.px(2.5))
    percent = f"{int(round(ratio * 100))}%"
    canvas.draw_text(percent, (cx, cy + radius + canvas.px(16)), role="numeral", color=theme.rgb("primary"), anchor="mt")
    caption_y = view.bottom - canvas.px(4)
    before_color = theme.rgb("ink") if progress < 0.5 else theme.rgb("sub")
    after_color = theme.rgb("primary") if progress >= 0.5 else theme.rgb("sub")
    left = canvas.draw_text(before["text"], (view.x, caption_y), role="label", color=before_color, anchor="lb")
    icon = canvas.px(22)
    icon_x = left[0] + left[2] + canvas.px(10)
    canvas.draw_icon("arrow-right", icon_x, caption_y - icon - canvas.px(2), icon, theme.rgb("sub"))
    canvas.draw_text(after["text"], (icon_x + icon + canvas.px(10), caption_y), role="label", color=after_color, anchor="lb")
    legend_y = view.y
    canvas.circle(view.x + dot, legend_y + dot, dot, (*hot, 255))
    canvas.draw_text(params["wrappedLabel"], (view.x + canvas.px(22), legend_y + dot), role="caption", color=theme.rgb("ink"), anchor="lm")
    canvas.circle(view.cx, legend_y + dot, dot, theme.rgba("neutral"))
    canvas.draw_text(params["freeLabel"], (view.cx + canvas.px(16), legend_y + dot), role="caption", color=theme.rgb("sub"), anchor="lm")
