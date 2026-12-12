"""等轴排队。两层闸道铺满卡片，个体是带高光的色块。"""

from __future__ import annotations

from core.canvas import Canvas, lerp
from core.theme import Theme
from renderers.common import below_title
from renderers.grid import STROKE, STROKE_BOLD


def _project(x, y, z, origin, scale):
    sx = origin[0] + (x - y) * scale * 0.92
    sy = origin[1] + (x + y) * scale * 0.5 - z * scale
    return sx, sy


def _slab(canvas, theme, origin, scale, y, z, length, depth, fill):
    corners = [(0, y, z), (length, y, z), (length, y + depth, z), (0, y + depth, z)]
    points = [_project(*corner, origin, scale) for corner in corners]
    canvas.polygon(points, theme.rgba(fill))
    canvas.polyline([*points, points[0]], theme.rgb("ink"), max(canvas.px(STROKE), scale * 0.04))


def render(canvas: Canvas, theme: Theme, params: dict, elapsed: float, duration: float) -> None:
    del duration
    stage = below_title(canvas, theme, params.get("title") or "通道排队")
    length, depth = 8.4, 1.7
    back = (0.2, 2.35)
    front = (2.45, 0.0)

    def raw(x, y, z):
        return ((x - y) * 0.92, (x + y) * 0.5 - z)

    samples = [raw(x, y, lane[1]) for lane in (back, front) for x in (0, length) for y in (lane[0], lane[0] + depth)]
    min_x = min(point[0] for point in samples) - 1.1
    max_x = max(point[0] for point in samples) + 1.1
    min_y = min(point[1] for point in samples) - 1.6
    max_y = max(point[1] for point in samples) + 1.35
    aspect = (max_x - min_x) / max(1e-6, max_y - min_y)
    view = canvas.card(stage.fit(aspect), theme)
    scale = min(view.w / (max_x - min_x), view.h / (max_y - min_y))
    origin = (view.cx - (min_x + max_x) / 2 * scale, view.cy - (min_y + max_y) / 2 * scale)
    _slab(canvas, theme, origin, scale, back[0], back[1], length, depth, "neutralSoft")
    _slab(canvas, theme, origin, scale, front[0], front[1], length, depth, "neutralSofter")
    gate_x = 5.5

    def on_lane(x, lane, lift=0.42):
        y0, z0 = lane
        return _project(x, y0 + depth / 2, z0 + lift, origin, scale)

    agent_r = scale * 0.34
    for side in (0.2, depth - 0.2):
        foot = _project(gate_x, front[0] + side, front[1], origin, scale)
        head = _project(gate_x, front[0] + side, front[1] + 1.15, origin, scale)
        canvas.line(foot, head, theme.rgb("primary"), canvas.px(STROKE_BOLD))
    stream = int(params["streamCount"])
    for index in range(stream):
        phase = (elapsed * 0.45 + index / max(stream, 1)) % 1
        if phase < 0.04 or phase > 0.96:
            continue
        point = on_lane(0.4 + phase * (length - 0.8), back)
        canvas.glossy_dot(point[0], point[1], agent_r, theme.rgb("neutral"))
    crowd = int(params["crowdCount"])
    interval = float(params["releaseInterval"])
    spacing = min(0.78, (gate_x - 1.15) / max(1, crowd - 1))
    color = theme.rgb(params["agentColor"])
    for index in range(crowd):
        age = elapsed - index * interval
        slot_x = gate_x - 0.7 - index * spacing
        if age < 0:
            point = on_lane(slot_x, front)
        elif age < 0.85:
            point = on_lane(lerp(gate_x - 0.35, length - 0.4, age / 0.85), front)
        else:
            continue
        canvas.glossy_dot(point[0], point[1], agent_r * 1.05, color)
    back_label = on_lane(length * 0.42, back, 1.15)
    front_label = on_lane(length * 0.28, front, -0.15)
    canvas.draw_text(params["topLabel"], back_label, role="subtitle", color=theme.rgb("ink"), anchor="mb")
    canvas.draw_text(params["bottomLabel"], (front_label[0], front_label[1] + scale * 0.55), role="subtitle", color=theme.rgb("primary"), anchor="mt")
