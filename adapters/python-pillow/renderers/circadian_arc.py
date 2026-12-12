"""昼夜节律弧线。太阳沿轨道走向月亮，当前时段用主色胶囊标出。"""

from __future__ import annotations

from core.canvas import Canvas, smoothstep
from core.theme import Theme
from renderers.common import content_view


def _quad(p0, p1, p2, t: float):
    u = 1 - t
    return (
        u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
        u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1],
    )


def render(canvas: Canvas, theme: Theme, params: dict, elapsed: float, duration: float) -> None:
    view = content_view(canvas, theme, params.get("title") or "", card=False)
    phases = params["phases"]
    count = len(phases)
    travel_cap = params["progress"] if params.get("progress") is not None else 1.0
    local = 0 if duration <= 0 else max(0.0, min(1.0, elapsed / duration))
    travel = local * travel_cap
    margin = max(canvas.px(28), view.w * 0.06)
    portrait = view.h > view.w * 1.05
    if portrait:
        baseline = view.y + view.h * 0.60
        rise = min(view.w * 0.5, view.h * 0.32)
    else:
        baseline = view.y + view.h * 0.64
        rise = min(view.h * 0.42, view.w * 0.16)
    rise = max(canvas.px(80), rise)
    p0 = (view.x + margin, baseline)
    p2 = (view.right - margin, baseline)
    p1 = ((p0[0] + p2[0]) / 2, baseline - rise)
    canvas.vertical_wash((view.x, view.y, view.w, max(1, baseline - view.y)), theme.rgb("accentLight") if travel < 0.5 else theme.rgb("primarySoft"), 0.55 if travel < 0.5 else 0.4)
    track = [_quad(p0, p1, p2, i / 48) for i in range(49)]
    if params.get("showTrack", True):
        canvas.polyline(track, theme.rgba("primarySoft", 0.95), canvas.px(12))
        canvas.polyline(track, theme.rgb("primary"), canvas.px(3))
    night_at = 1.0
    for index, phase in enumerate(phases):
        if phase.get("icon") == "moon" or phase.get("id") == "night":
            night_at = 0 if count == 1 else index / (count - 1)
    active_pos = 0 if count == 1 else travel * (count - 1)
    active = max(0, min(count - 1, int(round(active_pos))))
    for index, phase in enumerate(phases):
        t = 0 if count == 1 else index / (count - 1)
        point = _quad(p0, p1, p2, t)
        on = index == active
        node = canvas.px(8 if on else 6)
        canvas.circle(point[0], point[1], node, theme.rgba("primary" if on else "surface"), outline=theme.rgb("primary" if on else "grid"), width=canvas.px(1.5))
        icon = canvas.px(32)
        icon_color = theme.rgb("primary" if on else "sub")
        canvas.draw_icon(phase["icon"], point[0] - icon / 2, point[1] - canvas.px(86) - icon / 2, icon, icon_color)
        label_y = point[1] + canvas.px(40)
        if on:
            # 先量字宽，再把胶囊垫在文字后面。
            probe = canvas.draw_text(phase["label"], (point[0], label_y), role="label", color=theme.rgb("onColor"), anchor="mt")
            pad_x, pad_y = canvas.px(14), canvas.px(6)
            canvas.pill((probe[0] - pad_x, probe[1] - pad_y, probe[2] + pad_x * 2, probe[3] + pad_y * 2), theme.rgba("primary"))
            canvas.draw_text(phase["label"], (point[0], label_y), role="label", color=theme.rgb("onColor"), anchor="mt")
        else:
            canvas.draw_text(phase["label"], (point[0], label_y), role="label", color=theme.rgb("sub"), anchor="mt")
    body = _quad(p0, p1, p2, travel)
    moon = smoothstep(max(0, night_at - 0.2), min(1, night_at + 0.02), travel)
    glow = theme.rgb("primary") if moon > 0.5 else theme.rgb("accent")
    canvas.glow_circle(body[0], body[1], canvas.px(30), glow, 0.5)
    icon_size = canvas.px(46)
    if moon < 0.98:
        canvas.draw_icon("sun", body[0] - icon_size / 2, body[1] - icon_size / 2, icon_size, theme.rgb("accent"))
    if moon > 0.02:
        canvas.draw_icon("moon", body[0] - icon_size / 2, body[1] - icon_size / 2, icon_size, theme.rgb("primary"))
