"""把受控 SVG 线标栅格化成带透明通道的位图。

只接受清单规格：24 网格、线宽 2、圆头圆角、`currentColor`、不填充。
不引入 SVG 库，路径在本文件里展平后交给 Pillow 描边。
"""

from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw

from .errors import RenderError

_TOKEN = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d*\.\d+|\d+)(?:[eE][-+]?\d+)?")


def _local(tag: str) -> str:
    return tag.split("}", 1)[1] if tag.startswith("{") else tag


def _num(value: str | None, default: float = 0.0) -> float:
    if value is None or value == "":
        return default
    return float(value)


def _points(text: str) -> list[tuple[float, float]]:
    nums = [float(item) for item in re.findall(r"[-+]?(?:\d*\.\d+|\d+)", text or "")]
    if len(nums) % 2:
        raise RenderError("点列个数不是偶数")
    return list(zip(nums[0::2], nums[1::2]))


def _flat(a, b, c, d, tol: float) -> bool:
    def dist(p) -> float:
        vx, vy = d[0] - a[0], d[1] - a[1]
        length = math.hypot(vx, vy)
        if length < 1e-8:
            return math.hypot(p[0] - a[0], p[1] - a[1])
        return abs((p[0] - a[0]) * vy - (p[1] - a[1]) * vx) / length

    return dist(b) <= tol and dist(c) <= tol


def _flatten_cubic(p0, p1, p2, p3, tol: float, out: list, depth: int = 0) -> None:
    if depth > 12 or _flat(p0, p1, p2, p3, tol):
        out.append(p3)
        return
    ab = tuple((p0[i] + p1[i]) / 2 for i in range(2))
    bc = tuple((p1[i] + p2[i]) / 2 for i in range(2))
    cd = tuple((p2[i] + p3[i]) / 2 for i in range(2))
    abbc = tuple((ab[i] + bc[i]) / 2 for i in range(2))
    bccd = tuple((bc[i] + cd[i]) / 2 for i in range(2))
    mid = tuple((abbc[i] + bccd[i]) / 2 for i in range(2))
    _flatten_cubic(p0, ab, abbc, mid, tol, out, depth + 1)
    _flatten_cubic(mid, bccd, cd, p3, tol, out, depth + 1)


def _flatten_quad(p0, p1, p2, tol: float, out: list, depth: int = 0) -> None:
    c1 = (p0[0] + 2 * p1[0]) / 3, (p0[1] + 2 * p1[1]) / 3
    c2 = (p2[0] + 2 * p1[0]) / 3, (p2[1] + 2 * p1[1]) / 3
    _flatten_cubic(p0, c1, c2, p2, tol, out, depth)


def _arc_points(x1, y1, rx, ry, phi_deg, large, sweep, x2, y2) -> list[tuple[float, float]]:
    """SVG 椭圆弧转成折线。算法来自 SVG 规范的端点到中心参数化。"""
    if math.hypot(x2 - x1, y2 - y1) < 1e-8:
        return []
    phi = math.radians(phi_deg % 360)
    rx, ry = abs(rx), abs(ry)
    if rx < 1e-8 or ry < 1e-8:
        return [(x2, y2)]
    cos_p, sin_p = math.cos(phi), math.sin(phi)
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p = cos_p * dx + sin_p * dy
    y1p = -sin_p * dx + cos_p * dy
    lam = (x1p * x1p) / (rx * rx) + (y1p * y1p) / (ry * ry)
    if lam > 1:
        scale = math.sqrt(lam)
        rx *= scale
        ry *= scale
    rx2, ry2 = rx * rx, ry * ry
    num = rx2 * ry2 - rx2 * y1p * y1p - ry2 * x1p * x1p
    den = rx2 * y1p * y1p + ry2 * x1p * x1p
    coef = 0.0 if den <= 1e-12 else math.sqrt(max(0.0, num / den))
    if large == sweep:
        coef = -coef
    cxp = coef * rx * y1p / ry
    cyp = coef * -ry * x1p / rx
    cx = cos_p * cxp - sin_p * cyp + (x1 + x2) / 2
    cy = sin_p * cxp + cos_p * cyp + (y1 + y2) / 2

    def angle(ux, uy, vx, vy) -> float:
        dot = ux * vx + uy * vy
        norm = math.hypot(ux, uy) * math.hypot(vx, vy)
        value = math.acos(max(-1.0, min(1.0, dot / norm if norm else 1.0)))
        if ux * vy - uy * vx < 0:
            value = -value
        return value

    theta1 = angle(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    delta = angle((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not sweep and delta > 0:
        delta -= 2 * math.pi
    elif sweep and delta < 0:
        delta += 2 * math.pi
    steps = max(8, int(abs(delta) * max(rx, ry) * 0.9))
    points = []
    for step in range(1, steps + 1):
        theta = theta1 + delta * step / steps
        x = cx + rx * math.cos(theta) * cos_p - ry * math.sin(theta) * sin_p
        y = cy + rx * math.cos(theta) * sin_p + ry * math.sin(theta) * cos_p
        points.append((x, y))
    return points


def _parse_path(d: str, ops: list, tol: float = 0.12) -> None:
    tokens = _TOKEN.findall(d)
    index = 0
    command = None
    cx = cy = sx = sy = 0.0
    prev_ctrl = None
    prev = ""
    sub: list[tuple[float, float]] = []

    def take() -> float:
        nonlocal index
        if index >= len(tokens) or tokens[index].isalpha():
            raise RenderError("SVG 路径参数不足")
        value = float(tokens[index])
        index += 1
        return value

    def flush(close: bool) -> None:
        nonlocal sub, cx, cy
        if len(sub) >= 2:
            if close and sub[0] != sub[-1]:
                sub.append(sub[0])
            ops.append(("poly", sub))
        if close:
            cx, cy = sx, sy
        sub = []

    while index < len(tokens):
        token = tokens[index]
        if token.isalpha():
            command = token
            index += 1
        elif command is None:
            raise RenderError("SVG 路径缺少命令")
        elif command in "Mm":
            command = "L" if command == "M" else "l"
        if command in "Zz":
            flush(True)
            prev = "Z"
            prev_ctrl = None
            continue
        relative = command.islower()
        kind = command.upper()
        if kind == "M":
            if len(sub) >= 2:
                ops.append(("poly", sub))
            x, y = take(), take()
            if relative:
                x += cx
                y += cy
            cx, cy = sx, sy = x, y
            sub = [(x, y)]
            prev_ctrl = None
            prev = "M"
            command = "l" if relative else "L"
        elif kind == "L":
            x, y = take(), take()
            if relative:
                x += cx
                y += cy
            sub.append((x, y))
            cx, cy = x, y
            prev_ctrl = None
            prev = "L"
        elif kind == "H":
            x = take()
            if relative:
                x += cx
            sub.append((x, cy))
            cx = x
            prev_ctrl = None
            prev = "H"
        elif kind == "V":
            y = take()
            if relative:
                y += cy
            sub.append((cx, y))
            cy = y
            prev_ctrl = None
            prev = "V"
        elif kind == "C":
            c1 = (take(), take())
            c2 = (take(), take())
            x, y = take(), take()
            if relative:
                c1 = (c1[0] + cx, c1[1] + cy)
                c2 = (c2[0] + cx, c2[1] + cy)
                x += cx
                y += cy
            _flatten_cubic((cx, cy), c1, c2, (x, y), tol, sub)
            prev_ctrl = c2
            cx, cy = x, y
            prev = "C"
        elif kind == "S":
            c1 = (2 * cx - prev_ctrl[0], 2 * cy - prev_ctrl[1]) if prev in "CS" and prev_ctrl else (cx, cy)
            c2 = (take(), take())
            x, y = take(), take()
            if relative:
                c2 = (c2[0] + cx, c2[1] + cy)
                x += cx
                y += cy
            _flatten_cubic((cx, cy), c1, c2, (x, y), tol, sub)
            prev_ctrl = c2
            cx, cy = x, y
            prev = "S"
        elif kind == "Q":
            c1 = (take(), take())
            x, y = take(), take()
            if relative:
                c1 = (c1[0] + cx, c1[1] + cy)
                x += cx
                y += cy
            _flatten_quad((cx, cy), c1, (x, y), tol, sub)
            prev_ctrl = c1
            cx, cy = x, y
            prev = "Q"
        elif kind == "T":
            c1 = (2 * cx - prev_ctrl[0], 2 * cy - prev_ctrl[1]) if prev in "QT" and prev_ctrl else (cx, cy)
            x, y = take(), take()
            if relative:
                x += cx
                y += cy
            _flatten_quad((cx, cy), c1, (x, y), tol, sub)
            prev_ctrl = c1
            cx, cy = x, y
            prev = "T"
        elif kind == "A":
            rx, ry, phi = take(), take(), take()
            large, sweep = take(), take()
            x, y = take(), take()
            if relative:
                x += cx
                y += cy
            sub.extend(_arc_points(cx, cy, rx, ry, phi, large >= 0.5, sweep >= 0.5, x, y))
            cx, cy = x, y
            prev_ctrl = None
            prev = "A"
        else:
            raise RenderError(f"不支持的路径命令 {command}")
    if len(sub) >= 2:
        ops.append(("poly", sub))


def _parse_svg(path: Path) -> list:
    try:
        root = ET.fromstring(path.read_text(encoding="utf-8"))
    except ET.ParseError as exc:
        raise RenderError(f"{path.name} 无法解析：{exc}") from exc
    ops: list = []
    for node in root.iter():
        name = _local(node.tag)
        if name in {"svg", "title", "desc", "g"}:
            continue
        if name == "path":
            _parse_path(node.attrib.get("d", ""), ops)
        elif name == "circle":
            ops.append(("circle", _num(node.attrib.get("cx"), 12), _num(node.attrib.get("cy"), 12), _num(node.attrib.get("r"))))
        elif name == "ellipse":
            ops.append(
                (
                    "ellipse",
                    _num(node.attrib.get("cx"), 12),
                    _num(node.attrib.get("cy"), 12),
                    _num(node.attrib.get("rx")),
                    _num(node.attrib.get("ry")),
                )
            )
        elif name == "rect":
            rx = _num(node.attrib.get("rx"), _num(node.attrib.get("ry")))
            ops.append(
                (
                    "rect",
                    _num(node.attrib.get("x")),
                    _num(node.attrib.get("y")),
                    _num(node.attrib.get("width")),
                    _num(node.attrib.get("height")),
                    rx,
                )
            )
        elif name == "line":
            ops.append(
                (
                    "poly",
                    [
                        (_num(node.attrib.get("x1")), _num(node.attrib.get("y1"))),
                        (_num(node.attrib.get("x2")), _num(node.attrib.get("y2"))),
                    ],
                )
            )
        elif name in {"polyline", "polygon"}:
            pts = _points(node.attrib.get("points", ""))
            if name == "polygon" and pts and pts[0] != pts[-1]:
                pts = [*pts, pts[0]]
            ops.append(("poly", pts))
        else:
            raise RenderError(f"{path.name} 含有适配器不绘制的标签 {name}")
    return ops


@lru_cache(maxsize=512)
def _geometry(path_str: str, mtime_ns: int) -> tuple:
    del mtime_ns
    return tuple(_parse_svg(Path(path_str)))


def rasterize_svg(path: Path, size: int, color: tuple[int, int, int]) -> Image.Image:
    """把一个 24×24 线标画成 `size` 像素的 RGBA 图，描边颜色来自主题角色。"""
    if size < 4:
        raise RenderError("图标尺寸过小")
    try:
        ops = _geometry(str(path), path.stat().st_mtime_ns)
    except OSError as exc:
        raise RenderError(f"无法读取图标 {path.name}：{exc}") from exc
    image = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    scale = size / 24
    stroke = max(1, int(round(2 * scale)))
    fill = (*color, 255)

    def xy(point) -> tuple[float, float]:
        return point[0] * scale, point[1] * scale

    for op in ops:
        kind = op[0]
        if kind == "poly":
            pts = [xy(point) for point in op[1]]
            if len(pts) >= 2:
                draw.line(pts, fill=fill, width=stroke, joint="curve")
                radius = stroke / 2
                for px, py in (pts[0], pts[-1]):
                    draw.ellipse((px - radius, py - radius, px + radius, py + radius), fill=fill)
        elif kind == "circle":
            cx, cy, radius = op[1] * scale, op[2] * scale, op[3] * scale
            box = (cx - radius, cy - radius, cx + radius, cy + radius)
            draw.ellipse(box, outline=fill, width=stroke)
        elif kind == "ellipse":
            cx, cy, rx, ry = op[1] * scale, op[2] * scale, op[3] * scale, op[4] * scale
            draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), outline=fill, width=stroke)
        elif kind == "rect":
            x, y, w, h, rx = op[1] * scale, op[2] * scale, op[3] * scale, op[4] * scale, op[5] * scale
            draw.rounded_rectangle((x, y, x + w, y + h), radius=rx, outline=fill, width=stroke)
    return image
