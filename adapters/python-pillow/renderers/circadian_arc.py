"""昼夜节律弧线。大标题、发光轨道和主色时段胶囊。"""

from __future__ import annotations

from core.canvas import Canvas, smoothstep
from core.theme import Theme
from renderers.common import below_title
from renderers.grid import BLOCK, ICON, ICON_HERO, ICON_OFF, RISE, STROKE, STROKE_BOLD, TRACK, WASH


def _quad(p0, p1, p2, t: float):
    u = 1 - t
    return (
        u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
        u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1],
    )


def render(canvas: Canvas, theme: Theme, params: dict, elapsed: float, duration: float) -> None:
    view = below_title(canvas, theme, params.get("title") or "")
    phases = params["phases"]
    count = len(phases)
    travel_cap = params["progress"] if params.get("progress") is not None else 1.0
    local = 0 if duration <= 0 else max(0.0, min(1.0, elapsed / duration))
    travel = local * float(travel_cap)
    portrait = view.h > view.w
    margin = view.w * (0.08 if portrait else 0.06)
    baseline = view.y + view.h * (0.62 if portrait else 0.7)
    rise = min(view.w * (0.42 if portrait else 0.2), view.h * 0.46)
    rise = max(canvas.px(RISE), rise)
    p0 = (view.x + margin, baseline)
    p2 = (view.right - margin, baseline)
    p1 = ((p0[0] + p2[0]) / 2, baseline - rise)
    wash_top = theme.rgb("accentLight") if travel < 0.55 else theme.rgb("primarySoft")
    canvas.vertical_wash((view.x, view.y, view.w, max(1, baseline - view.y + canvas.px(WASH))), wash_top, 0.7)
    track = [_quad(p0, p1, p2, index / 64) for index in range(65)]
    if params.get("showTrack", True):
        canvas.polyline(track, theme.rgba("primarySoft", 0.95), canvas.px(TRACK))
        canvas.polyline(track, theme.rgb("primary"), canvas.px(STROKE_BOLD))
    night_at = 1.0
    for index, phase in enumerate(phases):
        if phase.get("icon") == "moon" or phase.get("id") == "night":
            night_at = 0 if count == 1 else index / (count - 1)
    active = 0 if count == 1 else max(0, min(count - 1, int(round(travel * (count - 1)))))
    for index, phase in enumerate(phases):
        t = 0 if count == 1 else index / (count - 1)
        point = _quad(p0, p1, p2, t)
        on = index == active
        canvas.circle(point[0], point[1], canvas.space("sm") if on else canvas.space("xs"), theme.rgba("primary" if on else "surface"), outline=theme.rgb("primary" if on else "grid"), width=canvas.px(STROKE))
        icon = canvas.px(ICON if on else ICON_OFF)
        canvas.draw_icon(phase["icon"], point[0] - icon / 2, point[1] - canvas.px(BLOCK) - icon / 2, icon, theme.rgb("primary" if on else "ink"))
        label_y = point[1] + canvas.space("lg")
        if on:
            probe = canvas.draw_text(phase["label"], (point[0], label_y), role="subtitle", color=theme.rgb("onColor"), anchor="mt")
            pad_x, pad_y = canvas.space("md"), canvas.space("xs")
            canvas.pill((probe[0] - pad_x, probe[1] - pad_y, probe[2] + pad_x * 2, probe[3] + pad_y * 2), theme.rgba("primary"))
            canvas.draw_text(phase["label"], (point[0], label_y), role="subtitle", color=canvas.text_on(theme.rgb("primary")), anchor="mt")
        else:
            canvas.draw_text(phase["label"], (point[0], label_y), role="label", color=theme.rgb("ink"), anchor="mt")
    body = _quad(p0, p1, p2, travel)
    moon = smoothstep(max(0.0, night_at - 0.18), min(1.0, night_at + 0.02), travel)
    glow = theme.rgb("primary") if moon > 0.55 else theme.rgb("accent")
    canvas.glow_circle(body[0], body[1], canvas.space("xl"), glow, 0.55)
    icon_size = canvas.px(ICON_HERO)
    if moon < 0.98:
        canvas.draw_icon("sun", body[0] - icon_size / 2, body[1] - icon_size / 2, icon_size, theme.rgb("accent"))
    if moon > 0.02:
        canvas.draw_icon("moon", body[0] - icon_size / 2, body[1] - icon_size / 2, icon_size, theme.rgb("primary"))
