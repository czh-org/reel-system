"""五种机制。用双层粒、屏障和外壳把结构画满，而不是只留一条细线。"""

from __future__ import annotations

import math

from core.canvas import Canvas, View, lerp, lerp_rgb
from core.errors import RenderError
from core.theme import Theme
from renderers.common import below_title, span


class Board:
    """把 1080 宽的设计坐标放进一块卡片，横屏只等比留边。"""

    def __init__(self, canvas: Canvas, view: View, height: float = 1210):
        self.canvas = canvas
        self.theme = canvas.theme
        self.k = min(view.w / 1080, view.h / height)
        self.ox = view.x + (view.w - 1080 * self.k) / 2
        self.oy = view.y + (view.h - height * self.k) / 2

    def xy(self, x: float, y: float) -> tuple[float, float]:
        return self.ox + x * self.k, self.oy + y * self.k

    def u(self, value: float) -> float:
        return value * self.k


def _lipid(board: Board, x: float, y: float, angle: float, head, tail, hr: float = 16, tl: float = 42) -> None:
    canvas = board.canvas
    ux, uy = math.cos(angle), math.sin(angle)
    nx, ny = -uy, ux
    off = hr * 0.48
    for sign in (-1, 1):
        x0 = x + nx * off * sign + ux * hr * 0.55
        y0 = y + ny * off * sign + uy * hr * 0.55
        x1 = x + nx * off * sign + ux * tl
        y1 = y + ny * off * sign + uy * tl
        canvas.line(board.xy(x0, y0), board.xy(x1, y1), tail, board.u(5))
        canvas.circle(*board.xy(x1, y1), board.u(3), (*tail, 255))
    canvas.circle(*board.xy(x, y), board.u(hr), (*head, 255))
    canvas.circle(*board.xy(x - hr * 0.28, y - hr * 0.28), board.u(hr * 0.28), (*board.theme.rgb("highlight"), 210))


def _channel(canvas, theme, params, progress, view: View) -> None:
    board = Board(canvas, view, 1280)
    head = theme.rgb(params["carrierColor"])
    membrane = theme.rgb("primary")
    tail = lerp_rgb(theme.rgb("surface"), membrane, 0.55)
    cx = 540
    for index in range(-8, 9):
        if abs(index) <= 2:
            continue
        x = cx + 58 * index
        _lipid(board, x, 560, math.pi / 2, membrane, tail, 18, 48)
        _lipid(board, x, 700, -math.pi / 2, membrane, tail, 18, 48)
    gap = 70 + 24 * math.sin(progress * math.pi)
    for sign in (-1, 1):
        inner = cx + sign * gap
        outer = cx + sign * (gap + 118)
        box = (min(inner, outer), 500, abs(outer - inner), 260)
        canvas.round_rect(
            (board.xy(box[0], box[1])[0], board.xy(box[0], box[1])[1], board.u(box[2]), board.u(box[3])),
            board.u(40),
            fill=(*lerp_rgb(membrane, theme.rgb("primarySoft"), 0.35), 255),
        )
    count = int(params["carrierCount"])
    for index in range(count):
        phase = (progress * 1.15 + index / max(count, 1)) % 1
        row, col = divmod(index, 3)
        home_x = 250 + 160 * col
        home_y = 880 + row * 110
        if phase < 0.28:
            x, y = cx + 8 * math.sin(index), 430 - (index % 4) * 70
        elif phase < 0.62:
            u = (phase - 0.28) / 0.34
            x, y = cx, lerp(470, 620, u)
        else:
            u = (phase - 0.62) / 0.38
            x, y = lerp(cx, home_x, u), lerp(700, home_y, u)
        canvas.glossy_dot(*board.xy(x, y), board.u(26), head)
    _pills(board, 1180, params["inLabel"], params["outLabel"], params["carrierColor"], "primary")


def _shell(canvas, theme, params, progress, view: View) -> None:
    board = Board(canvas, view, 1280)
    head = theme.rgb(params["shellColor"])
    tail = lerp_rgb(theme.rgb("surface"), head, 0.5)
    cx, cy = 540, 620
    if progress > 0.35:
        canvas.circle(*board.xy(cx, cy), board.u(230), (*lerp_rgb(theme.rgb("surface"), theme.rgb("primarySoft"), 0.45), 255))
    rings = ((360, 28, math.pi), (250, 20, 0.0))
    for radius, count, flip in rings:
        for index in range(count):
            angle = 2 * math.pi * index / count
            start = (math.cos(angle) * 520, math.sin(angle) * 620)
            end = (math.cos(angle) * radius, math.sin(angle) * radius)
            u = span(progress, 0.08 + (index % 5) * 0.03, 0.72, "eio")
            x = cx + lerp(start[0], end[0], u)
            y = cy + lerp(start[1], end[1], u)
            _lipid(board, x, y, angle + flip, head, tail, 15, 40)
    for index, (ox, oy) in enumerate(((-70, -50), (80, -40), (0, 10), (-90, 50), (70, 70), (0, -110), (10, 110))):
        if span(progress, 0.05 + index * 0.04, 0.4, "eback") <= 0:
            continue
        canvas.glossy_dot(*board.xy(cx + ox, cy + oy), board.u(22), theme.rgb("accent"))
    _pills(board, 1160, params["innerLabel"], params["outerLabel"], "accent", params["shellColor"])


def _barrier(canvas, theme, params, progress, view: View) -> None:
    gap = canvas.px(16)
    top, bottom = view.split(2, "y", gap)
    _bounce(canvas, theme, params, progress, canvas.card(top, theme).inset(canvas.px(18)))
    _pass(canvas, theme, params, progress, canvas.card(bottom, theme).inset(canvas.px(18)))


def _bounce(canvas, theme, params, progress, view: View) -> None:
    board = Board(canvas, view, 520)
    color = theme.rgb(params["barrierColor"])

    def surface(x):
        return 250 - 28 * (1 - ((x - 540) / 420) ** 2)

    dots = []
    for index, bx in enumerate((220, 380, 540, 700, 860)):
        tau = (progress + index * 0.17) % 1
        height = 180 * 4 * tau * (1 - tau)
        dots.append((bx, height))
    arc = [(x, surface(x)) for x in range(80, 1001, 16)]
    canvas.polygon([board.xy(x, y) for x, y in arc] + [board.xy(1000, 80), board.xy(80, 80)], theme.rgba("surface"))
    canvas.polyline([board.xy(x, y) for x, y in arc], color, board.u(12))
    canvas.round_rect(
        (*board.xy(90, 300), board.u(900), board.u(180)),
        board.u(24),
        fill=theme.rgba("tint"),
    )
    for bx, height in dots:
        canvas.glossy_dot(*board.xy(bx, surface(bx) - 24 - height), board.u(22), theme.rgb("accent"))
    if progress > 0.25:
        _badge(canvas, board, 860, 360, theme.rgb("negative"), "cross")
    canvas.draw_text(params["blockedLabel"], board.xy(180, 470), role="label", color=theme.rgb("negative"), anchor="lm")


def _pass(canvas, theme, params, progress, view: View) -> None:
    board = Board(canvas, view, 520)
    color = theme.rgb("primary")
    opened = span(progress, 0.15, 0.7, "eio")
    cx, cy, radius = 540, 168, 86
    gap = radius * math.sin(opened * 1.4)
    pts = []
    for step in range(56):
        ang = opened * 1.15 + step / 55 * (math.tau - opened * 2.3)
        pts.append(board.xy(cx + radius * math.sin(ang), cy + radius * math.cos(ang)))
    if len(pts) > 2:
        canvas.polygon(pts, theme.rgba("primarySoft", 0.55))
        canvas.polyline(pts, color, board.u(10))
    for index, (ox, oy) in enumerate(((-40, -30), (42, -28), (0, 8), (-48, 36), (46, 40))):
        release = span(progress, 0.35 + index * 0.08, 0.85, "eio")
        x = lerp(cx + ox, 180 + index * 140, release)
        y = lerp(cy + oy, 300, release)
        if gap and release < 0.15:
            y = min(y, cy + radius - 8)
        canvas.glossy_dot(*board.xy(x, y), board.u(16), theme.rgb("accent"))
    if progress > 0.4:
        _badge(canvas, board, 900, 120, theme.rgb("positive"), "check")
    canvas.draw_text(params["passedLabel"], board.xy(160, 400), role="label", color=theme.rgb("positive"), anchor="lm")


def _structure(canvas, theme, params, progress, view: View) -> None:
    gap = canvas.px(16)
    left, right = view.split(2, "y", gap)
    _intact(canvas, theme, params, progress, left)
    _loose(canvas, theme, params, progress, right)


def _intact(canvas, theme, params, progress, view: View) -> None:
    canvas.card(view, theme)
    inner = view.inset(canvas.px(12))
    board = Board(canvas, inner, 480)
    color = theme.rgb(params["intactColor"])
    for index, (sx, sy) in enumerate(((300, 180), (760, 210))):
        wob = 1 + 0.02 * math.sin(progress * 6 + index)
        radius = 150 * wob
        canvas.circle(*board.xy(sx, sy), board.u(radius), (*lerp_rgb(theme.rgb("surface"), color, 0.2), 255), outline=color, width=board.u(10))
        canvas.circle(*board.xy(sx, sy), board.u(radius - 22), outline=(*lerp_rgb(theme.rgb("surface"), color, 0.55), 255), width=board.u(4))
        for ox, oy in ((-36, -20), (34, -24), (4, 32)):
            canvas.glossy_dot(*board.xy(sx + ox, sy + oy), board.u(18), theme.rgb("accent"))
    if progress > 0.35:
        _badge(canvas, board, 960, 70, theme.rgb("positive"), "check")
    canvas.draw_text(params["intactLabel"], board.xy(80, 430), role="label", color=theme.rgb(params["intactColor"]), anchor="lt")


def _loose(canvas, theme, params, progress, view: View) -> None:
    canvas.card(view, theme)
    inner = view.inset(canvas.px(12))
    board = Board(canvas, inner, 480)
    color = theme.rgb(params["looseColor"])
    seeds = ((180, 140, 90, 0.2), (420, 200, 110, 1.2), (700, 120, 80, 2.1), (860, 240, 100, 0.6), (300, 300, 70, 2.8), (620, 320, 95, 1.7))
    for x, y, radius, phase in seeds:
        start = phase
        pts = [
            board.xy(x + radius * math.cos(start + step / 10), y + radius * math.sin(start + step / 10))
            for step in range(8)
        ]
        canvas.polyline(pts, color, board.u(8))
    for index, (x, y) in enumerate(((160, 220), (360, 150), (540, 260), (760, 180), (480, 340), (240, 360), (680, 360), (900, 300))):
        canvas.glossy_dot(*board.xy(x + 12 * math.sin(progress * 4 + index), y), board.u(16), theme.rgb("accent"))
    if progress > 0.45:
        _badge(canvas, board, 960, 70, theme.rgb("negative"), "cross")
    canvas.draw_text(params["looseLabel"], board.xy(80, 430), role="label", color=theme.rgb(params["looseColor"]), anchor="lt")


def _micro(canvas, theme, params, progress, view: View) -> None:
    board = Board(canvas, view, 1280)
    cx, cy, radius = 540, 600, 420
    center = board.xy(cx, cy)
    bg = theme.rgb("bg")
    dark = 0.2126 * bg[0] + 0.7152 * bg[1] + 0.0722 * bg[2] < 90
    if dark:
        field = lerp_rgb(bg, theme.rgb("primary"), 0.14)
        tick = lerp_rgb(theme.rgb("primarySoft"), theme.rgb("ink"), 0.35)
        blob_fill = lerp_rgb(bg, theme.rgb("primarySoft"), 0.42)
        blob_line = theme.rgb("primary")
    else:
        field = lerp_rgb(theme.rgb("ink"), bg, 0.18)
        tick = theme.rgb("sub")
        blob_fill = lerp_rgb(theme.rgb("ink"), theme.rgb("neutral"), 0.45)
        blob_line = theme.rgb("grid")
    canvas.circle(*center, board.u(radius + 28), outline=tick, width=board.u(10))
    canvas.circle(*center, board.u(radius + 8), outline=theme.rgb("primary"), width=board.u(5))
    canvas.circle(*center, board.u(radius), (*field, 255))
    for index in range(48):
        ang = math.tau * index / 48
        inner = radius + 46
        outer = inner + (28 if index % 6 == 0 else 14)
        canvas.line(
            board.xy(cx + inner * math.cos(ang), cy + inner * math.sin(ang)),
            board.xy(cx + outer * math.cos(ang), cy + outer * math.sin(ang)),
            tick,
            board.u(4 if index % 6 == 0 else 2),
        )
    count = int(params["markerCount"])
    spots = [(-180, -160), (40, -200), (190, -40), (-40, 20), (150, 150), (-160, 170), (20, 210), (-220, 40)]
    shown = span(progress, 0.1, 0.45, "eout")
    for index, (ox, oy) in enumerate(spots[:count]):
        if shown <= 0:
            break
        x, y = cx + ox, cy + oy
        mark = 62
        canvas.circle(*board.xy(x, y), board.u(mark), (*blob_fill, 255), outline=blob_line, width=board.u(4))
        canvas.circle(*board.xy(x, y), board.u(mark - 16), outline=(*lerp_rgb(blob_fill, theme.rgb("highlight"), 0.35), 255), width=board.u(2))
        if index < 2 and progress > 0.4:
            canvas.circle(*board.xy(x, y), board.u(mark + 22), outline=theme.rgb("primary"), width=board.u(5))
    canvas.pill(
        (*_offset(board.xy(cx, 1120), -board.u(150), -board.u(28)), board.u(300), board.u(64)),
        theme.rgba("primary"),
    )
    canvas.draw_text(params["caption"], board.xy(cx, 1120), role="subtitle", color=theme.rgb("onColor"), anchor="mm")


def _offset(point, dx, dy):
    return point[0] + dx, point[1] + dy


def _badge(canvas, board, x, y, color, kind: str) -> None:
    canvas.circle(*board.xy(x, y), board.u(36), (*color, 255))
    if kind == "check":
        canvas.draw_icon("check", * _icon_box(board, x, y, 34), board.u(34), board.theme.rgb("onColor"))
    else:
        canvas.draw_icon("x-mark", *_icon_box(board, x, y, 34), board.u(34), board.theme.rgb("onColor"))


def _icon_box(board, x, y, size):
    px, py = board.xy(x, y)
    return px - board.u(size) / 2, py - board.u(size) / 2


def _pills(board, y, left, right, left_role, right_role) -> None:
    canvas, theme = board.canvas, board.theme
    for text, role, cx in ((left, left_role, 280), (right, right_role, 780)):
        canvas.pill((*_offset(board.xy(cx, y), -board.u(120), -board.u(32)), board.u(240), board.u(64)), theme.rgba(role))
        canvas.draw_text(text, board.xy(cx, y), role="label", color=canvas.text_on(theme.rgb(role)), anchor="mm")


def render(canvas: Canvas, theme: Theme, params: dict, elapsed: float, duration: float) -> None:
    progress = 0 if duration <= 0 else elapsed / duration
    variant = params.get("variant")
    if variant in {"barrier-crossing", "structure-compare"}:
        view = below_title(canvas, theme, params.get("title") or "")
    else:
        view = below_title(canvas, theme, params.get("title") or "")
        view = canvas.card(view, theme)
    if variant == "channel-transport":
        _channel(canvas, theme, params, progress, view)
    elif variant == "shell-assembly":
        _shell(canvas, theme, params, progress, view)
    elif variant == "barrier-crossing":
        _barrier(canvas, theme, params, progress, view)
    elif variant == "structure-compare":
        _structure(canvas, theme, params, progress, view)
    elif variant == "micro-view":
        _micro(canvas, theme, params, progress, view)
    else:
        raise RenderError(f"未知机制变体 {variant}")
