"""五种抽象机制。讲结构关系，不画具体行业。"""

from __future__ import annotations

import math

from core.canvas import Canvas, lerp
from core.errors import RenderError
from core.theme import Theme
from renderers.common import content_view, span


def _stage(canvas, theme, title):
    view = content_view(canvas, theme, title)
    aspect = 0.92 if view.h >= view.w else 1.6
    return view.fit(aspect)


def _channel(canvas, theme, params, progress, stage):
    mid = stage.cy
    height = min(stage.h * 0.28, canvas.px(150))
    box = (stage.x + stage.w * 0.08, mid - height / 2, stage.w * 0.84, height)
    canvas.round_rect(box, height / 2, fill=theme.rgba("tint"), outline=theme.rgb("primary"), width=canvas.px(2.5))
    canvas.draw_text(params["inLabel"], (box[0] + canvas.px(12), box[1] - canvas.px(8)), role="label", color=theme.rgb("sub"), anchor="lb")
    canvas.draw_text(params["outLabel"], (box[0] + box[2] - canvas.px(12), box[1] - canvas.px(8)), role="label", color=theme.rgb("primary"), anchor="rb")
    count = int(params["carrierCount"])
    radius = height * 0.22
    left, right = box[0] + height * 0.55, box[0] + box[2] - height * 0.55
    for index in range(count):
        phase = (progress * 1.15 + index / count) % 1
        if phase < 0.05 or phase > 0.95:
            continue
        x = lerp(left, right, phase)
        canvas.circle(x, mid, radius, theme.rgba(params["carrierColor"]))


def _shell(canvas, theme, params, progress, stage):
    grow = span(progress, 0.08, 0.7, "eout")
    cx, cy = stage.cx, stage.cy - canvas.px(8)
    outer = min(stage.w, stage.h) * 0.3
    inner = outer * 0.58
    canvas.circle(cx, cy, inner, theme.rgba("tint"))
    canvas.draw_text(params["innerLabel"], (cx, cy), role="label", color=theme.rgb("ink"), anchor="mm")
    if grow > 0.98:
        canvas.circle(cx, cy, outer, outline=theme.rgb(params["shellColor"]), width=canvas.px(4))
    elif grow > 0.01:
        bbox = (cx - outer, cy - outer, cx + outer, cy + outer)
        canvas.draw.arc(
            tuple(value * canvas.ss for value in bbox),
            start=-90,
            end=-90 + 360 * grow,
            fill=(*theme.rgb(params["shellColor"]), 255),
            width=max(2, int(round(canvas.px(4) * canvas.ss))),
        )
    canvas.draw_text(params["outerLabel"], (cx, cy + outer + canvas.px(22)), role="label", color=theme.rgb(params["shellColor"]), anchor="mt")


def _barrier(canvas, theme, params, progress, stage):
    wall_x = stage.x + stage.w * 0.58
    gap_top = stage.cy - stage.h * 0.08
    gap_bottom = stage.cy + stage.h * 0.08
    color = theme.rgb(params["barrierColor"])
    canvas.dashed_line((wall_x, stage.y + stage.h * 0.12), (wall_x, gap_top), color, canvas.px(3), canvas.px(8), canvas.px(6))
    canvas.dashed_line((wall_x, gap_bottom), (wall_x, stage.bottom - stage.h * 0.16), color, canvas.px(3), canvas.px(8), canvas.px(6))
    blocked = span(progress, 0.05, 0.4, "eout")
    for index, dy in enumerate((-0.22, -0.08, 0.08, 0.22)):
        x = lerp(stage.x + stage.w * 0.12, wall_x - canvas.px(28), blocked)
        y = stage.cy + stage.h * dy
        canvas.circle(x, y, canvas.px(11), theme.rgba("neutral"))
    passed = span(progress, 0.28, 0.82, "eio")
    px = lerp(stage.x + stage.w * 0.18, stage.right - stage.w * 0.16, passed)
    canvas.circle(px, stage.cy, canvas.px(13), theme.rgba("primary"))
    canvas.cross_mark((stage.x, stage.bottom - canvas.px(36), canvas.px(22), canvas.px(22)), theme.rgb("negative"), canvas.px(3))
    canvas.draw_text(params["blockedLabel"], (stage.x + canvas.px(30), stage.bottom - canvas.px(14)), role="label", color=theme.rgb("negative"), anchor="lb")
    canvas.check_mark((wall_x + canvas.px(16), stage.bottom - canvas.px(36), canvas.px(22), canvas.px(22)), theme.rgb("positive"), canvas.px(3))
    canvas.draw_text(params["passedLabel"], (wall_x + canvas.px(44), stage.bottom - canvas.px(14)), role="label", color=theme.rgb("positive"), anchor="lb")


def _structure(canvas, theme, params, progress, stage):
    loosen = span(progress, 0.12, 0.7, "eout")
    gap = canvas.px(18)
    cells = stage.split(2, "x", gap)
    specs = (
        (params["intactLabel"], params["intactColor"], False),
        (params["looseLabel"], params["looseColor"], True),
    )
    for cell, (label, color, loose) in zip(cells, specs):
        canvas.round_rect(cell.box, canvas.px(16), fill=theme.rgba("tint"), outline=theme.rgba("grid"), width=canvas.px(1))
        grid = 3
        pad = canvas.px(28)
        origin_x = cell.x + pad
        origin_y = cell.y + pad
        span_x = cell.w - pad * 2
        span_y = cell.h - pad * 2 - canvas.px(28)
        points = []
        jitter = ((-1, 0.4), (0.6, -0.8), (0.2, 0.7), (-0.7, -0.3), (0.1, 0.2), (0.8, -0.5), (-0.4, 0.6), (0.3, -0.2), (0.7, 0.5))
        for index in range(grid * grid):
            col, row = index % grid, index // grid
            jx, jy = jitter[index]
            amount = loosen * canvas.px(7) if loose else 0
            px = origin_x + span_x * col / 2 + jx * amount
            py = origin_y + span_y * row / 2 + jy * amount
            px = min(cell.right - canvas.px(18), max(cell.x + canvas.px(18), px))
            py = min(cell.bottom - canvas.px(42), max(cell.y + canvas.px(18), py))
            points.append((px, py))
        for index, point in enumerate(points):
            col, row = index % grid, index // grid
            if col < grid - 1:
                other = points[index + 1]
                if loose:
                    canvas.line(point, (lerp(point[0], other[0], 0.42), lerp(point[1], other[1], 0.42)), theme.rgb(color), canvas.px(2))
                else:
                    canvas.line(point, other, theme.rgb(color), canvas.px(2))
            if row < grid - 1:
                other = points[index + grid]
                if loose:
                    canvas.line(point, (lerp(point[0], other[0], 0.42), lerp(point[1], other[1], 0.42)), theme.rgb(color), canvas.px(2))
                else:
                    canvas.line(point, other, theme.rgb(color), canvas.px(2))
        for point in points:
            canvas.circle(point[0], point[1], canvas.px(5.5), theme.rgba(color))
        canvas.draw_text(label, (cell.cx, cell.bottom - canvas.px(16)), role="label", color=theme.rgb(color), anchor="mb")


def _micro(canvas, theme, params, progress, stage):
    radius = min(stage.w, stage.h) * 0.34
    cx, cy = stage.cx, stage.cy - canvas.px(12)
    canvas.circle(cx, cy, radius, theme.rgba("tint"), outline=theme.rgb("primary"), width=canvas.px(3))
    for tick in range(8):
        angle = tick * math.pi / 4
        inner = radius + canvas.px(8)
        outer = inner + canvas.px(10)
        canvas.line(
            (cx + math.cos(angle) * inner, cy + math.sin(angle) * inner),
            (cx + math.cos(angle) * outer, cy + math.sin(angle) * outer),
            theme.rgb("grid"),
            canvas.px(2),
        )
    count = int(params["markerCount"])
    spots = []
    for index in range(count):
        angle = -math.pi / 2 + index * (math.pi * 1.3 / max(1, count))
        dist = radius * (0.25 + 0.18 * (index % 3))
        spots.append((cx + math.cos(angle) * dist, cy + math.sin(angle) * dist))
    focus = span(progress, 0.1, 0.55, "eio")
    for index, (x, y) in enumerate(spots):
        canvas.circle(x, y, canvas.px(6), theme.rgba("accent"))
        if index == 0:
            canvas.circle(x, y, canvas.px(16) * (1.15 - 0.15 * focus), outline=theme.rgb("primary"), width=canvas.px(2))
    canvas.draw_text(params["caption"], (cx, cy + radius + canvas.px(28)), role="label", color=theme.rgb("sub"), anchor="mt")


def render(canvas: Canvas, theme: Theme, params: dict, elapsed: float, duration: float) -> None:
    progress = 0 if duration <= 0 else elapsed / duration
    stage = _stage(canvas, theme, params.get("title") or "")
    variant = params.get("variant")
    if variant == "channel-transport":
        _channel(canvas, theme, params, progress, stage)
    elif variant == "shell-assembly":
        _shell(canvas, theme, params, progress, stage)
    elif variant == "barrier-crossing":
        _barrier(canvas, theme, params, progress, stage)
    elif variant == "structure-compare":
        _structure(canvas, theme, params, progress, stage)
    elif variant == "micro-view":
        _micro(canvas, theme, params, progress, stage)
    else:
        raise RenderError(f"未知机制变体 {variant}")
