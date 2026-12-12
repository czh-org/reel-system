"""粒子占比。大号百分比、外壳和阵列一起占满卡片。"""

from __future__ import annotations

import numpy as np

from core.canvas import Canvas, lerp, lerp_rgb
from core.theme import Theme
from renderers.common import content_view, span
from renderers.grid import DOT, FIELD, STROKE, STROKE_BOLD


def render(canvas: Canvas, theme: Theme, params: dict, elapsed: float, duration: float) -> None:
    view = content_view(canvas, theme, params.get("title") or "")
    progress = span(0 if duration <= 0 else elapsed / duration, 0.08, 0.78, "eio")
    before, after = params["before"], params["after"]
    ratio = lerp(before["ratio"], after["ratio"], progress)
    total = int(params["total"])
    wrapped = int(round(ratio * total))
    footer = canvas.role_block("heroNum") + canvas.role_block("label") + canvas.space("md")
    field_h = max(canvas.px(FIELD), view.h - footer)
    radius = min(view.w * 0.42, field_h * 0.46)
    cx, cy = view.cx, view.y + field_h * 0.52
    canvas.circle(cx, cy, radius, theme.rgba("tint"), outline=theme.rgb("primary"), width=canvas.px(STROKE_BOLD))
    canvas.circle(cx, cy, radius - canvas.space("sm"), outline=theme.rgba("primarySoft"), width=canvas.px(STROKE))
    index = np.arange(total)
    dist = np.sqrt((index + 0.5) / total) * radius * 0.78
    theta = index * np.pi * (3 - np.sqrt(5))
    xs = cx + dist * np.cos(theta)
    ys = cy + dist * np.sin(theta)
    dot = max(canvas.px(DOT), radius * 0.055)
    hot = lerp_rgb(theme.rgb(before["color"]), theme.rgb(after["color"]), progress)
    for i in range(total):
        color = hot if i < wrapped else theme.rgb("neutral")
        canvas.glossy_dot(float(xs[i]), float(ys[i]), dot, color)
    if wrapped:
        ring = float(dist[min(wrapped, total) - 1]) + dot * 2.2
        canvas.circle(cx, cy, ring, outline=theme.rgb(after["color"]), width=canvas.px(STROKE))
    percent = f"{int(round(ratio * 100))}%"
    canvas.draw_text(percent, (cx, cy + radius + canvas.space("xs")), role="heroNum", color=theme.rgb("primary"), anchor="mt")
    caption_y = view.bottom - canvas.space("xs")
    before_color = theme.rgb("ink") if progress < 0.5 else theme.rgb("sub")
    after_color = theme.rgb("primary") if progress >= 0.5 else theme.rgb("sub")
    left = canvas.draw_text(before["text"], (view.x, caption_y), role="label", color=before_color, anchor="lb")
    icon = canvas.space("lg")
    icon_x = left[0] + left[2] + canvas.space("sm")
    canvas.draw_icon("arrow-right", icon_x, caption_y - icon, icon, theme.rgb("ink"))
    canvas.draw_text(after["text"], (icon_x + icon + canvas.space("sm"), caption_y), role="label", color=after_color, anchor="lb")
    dot_y = view.y + canvas.space("xs")
    canvas.glossy_dot(view.x + canvas.space("sm"), dot_y, canvas.space("sm"), hot)
    canvas.draw_text(params["wrappedLabel"], (view.x + canvas.space("lg"), dot_y), role="body", color=theme.rgb("ink"), anchor="lm")
    canvas.glossy_dot(view.cx, dot_y, canvas.space("sm"), theme.rgb("neutral"))
    canvas.draw_text(params["freeLabel"], (view.cx + canvas.space("md"), dot_y), role="body", color=theme.rgb("sub"), anchor="lm")
