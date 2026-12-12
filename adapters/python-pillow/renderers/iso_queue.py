"""等轴排队。上层畅通，下层排队后按间隔放行。人物是色块，不是肖像。"""

from __future__ import annotations

from core.canvas import Canvas, lerp
from core.theme import Theme
from renderers.common import content_view


def _project(x, y, z, origin, scale):
    sx = origin[0] + (x - y) * scale * 0.9
    sy = origin[1] + (x + y) * scale * 0.46 - z * scale
    return sx, sy


def _slab(canvas, theme, origin, scale, y, z, length, depth, fill):
    corners = [(0, y, z), (length, y, z), (length, y + depth, z), (0, y + depth, z)]
    points = [_project(*corner, origin, scale) for corner in corners]
    canvas.polygon(points, theme.rgba(fill))
    canvas.polyline([*points, points[0]], theme.rgb("grid"), canvas.px(1.5))


def _agent(canvas, theme, point, scale, color):
    rx, ry = scale * 0.34, scale * 0.24
    canvas.round_rect((point[0] - rx, point[1] - ry * 1.6, rx * 2, ry * 2.1), ry, fill=theme.rgba(color))


def render(canvas: Canvas, theme: Theme, params: dict, elapsed: float, duration: float) -> None:
    del duration
    view = content_view(canvas, theme, None, card=True)
    stage = view.inset(canvas.px(8))
    length, depth = 8.2, 1.45
    back = (0.15, 2.15)
    front = (2.25, 0.0)

    def raw(x, y, z):
        return ((x - y) * 0.9, (x + y) * 0.46 - z)

    samples = []
    for lane_y, lane_z in (back, front):
        for x in (0, length):
            for y in (lane_y, lane_y + depth):
                samples.append(raw(x, y, lane_z))
    min_x = min(point[0] for point in samples) - 0.7
    max_x = max(point[0] for point in samples) + 0.7
    min_y = min(point[1] for point in samples) - 1.35
    max_y = max(point[1] for point in samples) + 1.15
    scale = min(stage.w / (max_x - min_x), stage.h / (max_y - min_y))
    origin = (
        stage.cx - (min_x + max_x) / 2 * scale,
        stage.cy - (min_y + max_y) / 2 * scale,
    )
    _slab(canvas, theme, origin, scale, back[0], back[1], length, depth, "neutralSoft")
    _slab(canvas, theme, origin, scale, front[0], front[1], length, depth, "neutralSofter")
    gate_x = 5.6

    def on_lane(x, lane):
        y0, z0 = lane
        return _project(x, y0 + depth / 2, z0 + 0.28, origin, scale)

    for side in (0.15, depth - 0.15):
        foot = _project(gate_x, front[0] + side, front[1], origin, scale)
        head = _project(gate_x, front[0] + side, front[1] + 0.95, origin, scale)
        canvas.line(foot, head, theme.rgb("primary"), canvas.px(3))
    stream = int(params["streamCount"])
    for index in range(stream):
        phase = (elapsed * 0.45 + index / stream) % 1
        if phase < 0.05 or phase > 0.95:
            continue
        _agent(canvas, theme, on_lane(0.45 + phase * (length - 0.9), back), scale, "neutral")
    crowd = int(params["crowdCount"])
    interval = float(params["releaseInterval"])
    spacing = min(0.72, (gate_x - 1.1) / max(1, crowd - 1))
    for index in range(crowd):
        age = elapsed - index * interval
        slot_x = gate_x - 0.65 - index * spacing
        if age < 0:
            point = on_lane(slot_x, front)
        elif age < 0.8:
            point = on_lane(lerp(gate_x - 0.4, length - 0.35, age / 0.8), front)
        else:
            continue
        _agent(canvas, theme, point, scale, params["agentColor"])
    back_label = on_lane(length / 2, back)
    front_label = on_lane(length / 2, front)
    canvas.draw_text(params["topLabel"], (back_label[0], back_label[1] - scale * 0.95), role="label", color=theme.rgb("sub"), anchor="mb")
    canvas.draw_text(params["bottomLabel"], (front_label[0], front_label[1] + scale * 0.72), role="label", color=theme.rgb("primary"), anchor="mt")
