"""画布、安全区、2× 超采样、缓动和受控图标。

逻辑坐标是主题画幅上的像素。内部按 supersample 放大绘制，导出时缩回，
避免细线和文字发虚。颜色只从主题角色来，不在这里写死色值。
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .errors import RenderError
from .io import load_json, repo_root
from .kit import contains_emoji
from .svgdraw import rasterize_svg
from .theme import Theme

_CURVES = {
    "linear": (0.0, 0.0, 1.0, 1.0),
    "smooth": (0.0, 0.0, 1.0, 1.0),
    "easeOutCubic": (0.33, 1.0, 0.68, 1.0),
    "eout": (0.33, 1.0, 0.68, 1.0),
    "easeInOutCubic": (0.65, 0.0, 0.35, 1.0),
    "eio": (0.65, 0.0, 0.35, 1.0),
    "easeOutBack": (0.34, 1.56, 0.64, 1.0),
    "eback": (0.34, 1.56, 0.64, 1.0),
}


def clamp(value: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if value < lo else hi if value > hi else value


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def lerp_rgb(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(round(lerp(a[i], b[i], t))) for i in range(3))


def smoothstep(edge0: float, edge1: float, value: float) -> float:
    if edge1 <= edge0:
        return 1.0 if value >= edge1 else 0.0
    x = clamp((value - edge0) / (edge1 - edge0))
    return x * x * (3 - 2 * x)


def easing(name: str, t: float) -> float:
    """白名单缓动。记忆名：smooth / eout / eio / eback。easeOutBack 允许轻微过冲。"""
    if name not in _CURVES:
        raise RenderError(f"缓动不在白名单中：{name}")
    t = clamp(t)
    x1, y1, x2, y2 = _CURVES[name]
    if (x1, y1, x2, y2) == (0.0, 0.0, 1.0, 1.0):
        return t
    guess = t
    for _ in range(10):
        u = 1 - guess
        x = 3 * u * u * guess * x1 + 3 * u * guess * guess * x2 + guess**3
        dx = 3 * u * u * x1 + 6 * u * guess * (x2 - x1) + 3 * guess * guess * (1 - x2)
        if abs(dx) < 1e-6:
            break
        guess = clamp(guess - (x - t) / dx)
    u = 1 - guess
    return 3 * u * u * guess * y1 + 3 * u * guess * guess * y2 + guess**3


def _is_cjk(char: str) -> bool:
    code = ord(char)
    return (
        0x2E80 <= code <= 0x9FFF
        or 0xF900 <= code <= 0xFAFF
        or 0xFE30 <= code <= 0xFE4F
        or 0xFF00 <= code <= 0xFFEF
        or 0x3000 <= code <= 0x303F
        or 0x3040 <= code <= 0x30FF
        or 0xAC00 <= code <= 0xD7AF
    )


def wrap_tokens(text: str) -> list[str]:
    """按汉字、西文单词和空白切开，供换行使用。汉字可以在字与字之间断开。"""
    tokens: list[str] = []
    word = ""
    for char in text:
        if _is_cjk(char):
            if word:
                tokens.append(word)
                word = ""
            tokens.append(char)
        elif char.isspace():
            if word:
                tokens.append(word)
                word = ""
            if tokens and tokens[-1].isspace():
                tokens[-1] += char
            else:
                tokens.append(char)
        else:
            word += char
    if word:
        tokens.append(word)
    return tokens


def split_runs(text: str) -> list[tuple[str, str]]:
    """把中英混排拆开。汉字走中文字体，拉丁字母和数字走拉丁字体。"""
    runs: list[tuple[str, str]] = []
    buffer = ""
    script = ""
    for char in text:
        kind = "cjk" if _is_cjk(char) else "latin"
        if script and kind != script:
            runs.append((buffer, script))
            buffer = ""
        script = kind
        buffer += char
    if buffer:
        runs.append((buffer, script))
    return runs


def _rgba(color):
    """三通道补成不透明。None 保持不画。"""
    if color is None:
        return None
    if len(color) == 4:
        return color
    return (*color, 255)


def _even(value: float) -> int:
    number = max(2, int(round(value)))
    return number if number % 2 == 0 else number + 1


@dataclass
class View:
    """一块逻辑像素矩形。split 把它切成等分，fit 在里面等比放入。"""

    x: float
    y: float
    w: float
    h: float

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def bottom(self) -> float:
        return self.y + self.h

    @property
    def cx(self) -> float:
        return self.x + self.w / 2

    @property
    def cy(self) -> float:
        return self.y + self.h / 2

    @property
    def box(self) -> tuple[float, float, float, float]:
        return (self.x, self.y, self.w, self.h)

    def inset(self, px: float, py: float | None = None) -> "View":
        py = px if py is None else py
        return View(self.x + px, self.y + py, max(1, self.w - 2 * px), max(1, self.h - 2 * py))

    def fit(self, aspect: float) -> "View":
        """aspect 是宽比高。放不下时留边，不拉变形。"""
        if self.h <= 0 or aspect <= 0:
            return self
        if self.w / self.h > aspect:
            h = self.h
            w = h * aspect
        else:
            w = self.w
            h = w / aspect
        return View(self.cx - w / 2, self.cy - h / 2, w, h)

    def split(self, count: int, axis: str = "x", gap: float = 0) -> list["View"]:
        if count <= 0:
            return []
        if axis == "y":
            slot = (self.h - gap * (count - 1)) / count
            return [View(self.x, self.y + i * (slot + gap), self.w, max(1, slot)) for i in range(count)]
        slot = (self.w - gap * (count - 1)) / count
        return [View(self.x + i * (slot + gap), self.y, max(1, slot), self.h) for i in range(count)]


class IconLibrary:
    def __init__(self, root):
        manifest = load_json(root / "assets" / "icons" / "manifest.json")
        self.ids = [icon["id"] for icon in manifest.get("icons", [])]
        self.id_set = set(self.ids)
        self.directory = root / "assets" / "icons" / "svg"
        self._cache: dict[tuple, Image.Image] = {}

    def sprite(self, icon_id: str, size: int, color: tuple[int, int, int]) -> Image.Image:
        if icon_id not in self.id_set:
            raise RenderError(f"图标未登记：{icon_id}")
        key = (icon_id, size, color)
        cached = self._cache.get(key)
        if cached is not None:
            return cached
        path = self.directory / f"{icon_id}.svg"
        if not path.is_file():
            raise RenderError(f"缺少图标文件 {icon_id}.svg")
        image = rasterize_svg(path, size, color)
        self._cache[key] = image
        return image


class Canvas:
    def __init__(
        self,
        theme: Theme,
        aspect: str,
        *,
        pixel_scale: float = 1.0,
        supersample: int = 2,
        transparent: bool = False,
        icons: IconLibrary | None = None,
        auditor=None,
        shot_id: str = "shot",
    ):
        frame = theme.frame(aspect)
        self.theme = theme
        self.aspect = aspect
        self.w = _even(frame["width"] * pixel_scale)
        self.h = _even(frame["height"] * pixel_scale)
        self.ss = max(1, int(supersample))
        self.transparent = transparent
        self.auditor = auditor
        self.shot_id = shot_id
        self.icons = icons or IconLibrary(repo_root())
        self.safe = frame["safe"]
        self.image = Image.new("RGBA", (self.w * self.ss, self.h * self.ss), (0, 0, 0, 0))
        # 显式 RGBA。半透明色要再合成到现有像素上，不能只把 alpha 写进新像素。
        self.draw = ImageDraw.Draw(self.image, "RGBA")
        self._fonts: dict[tuple, ImageFont.FreeTypeFont] = {}

    def px(self, design: float) -> float:
        """把短边 1080 上的设计像素换成当前画幅的逻辑像素。"""
        return design * min(self.w, self.h) / 1080

    def space(self, step: str) -> float:
        """8px 栅格阶梯，已按当前画幅缩放。"""
        return self.px(self.theme.space(step))

    def role_block(self, role: str) -> float:
        spec = self.theme.role(role)
        return self.px(spec["size"] * spec.get("lineHeight", 1.2))

    def stage_view(self) -> View:
        """安全区。关键文字和数字放在这里。"""
        safe = self.safe
        return View(
            self.w * safe["left"],
            self.h * safe["top"],
            self.w * (1 - safe["left"] - safe["right"]),
            self.h * (1 - safe["top"] - safe["bottom"]),
        )

    def fit_view(self, aspect: float) -> View:
        """在安全区里等比放入一块内容，横屏留边，不拉扁。"""
        return self.stage_view().fit(aspect)

    def split(self, view: View, count: int, axis: str = "x", gap: float = 0) -> list[View]:
        return view.split(count, axis, gap)

    def fill_background(self) -> None:
        if self.transparent:
            return
        self.rect((0, 0, self.w, self.h), self.theme.rgba("bg"))

    def rect(self, box, fill) -> None:
        x, y, w, h = box
        x0, y0, x1, y1 = x * self.ss, y * self.ss, (x + w) * self.ss, (y + h) * self.ss

        def paint(draw, ox, oy):
            draw.rectangle((x0 - ox, y0 - oy, x1 - ox, y1 - oy), fill=_rgba(fill))

        self._blend((x0, y0, x1, y1), paint)

    def round_rect(self, box, radius: float, fill=None, outline=None, width: float = 1) -> None:
        x, y, w, h = box
        radius = max(0, min(radius, w / 2, h / 2))
        stroke = max(1, int(round(width * self.ss))) if outline else 0
        x0, y0, x1, y1 = x * self.ss, y * self.ss, (x + w) * self.ss, (y + h) * self.ss

        def paint(draw, ox, oy):
            draw.rounded_rectangle(
                (x0 - ox, y0 - oy, x1 - ox, y1 - oy),
                radius=radius * self.ss,
                fill=_rgba(fill),
                outline=_rgba(outline),
                width=stroke or 1,
            )

        self._blend((x0, y0, x1, y1), paint, pad=stroke + 2)

    def card(self, view: View, theme: Theme | None = None) -> View:
        """圆角卡片。细描边，没有偏移色条。返回扣掉内边距之后的区域。"""
        theme = theme or self.theme
        self.round_rect(
            view.box,
            self.px(36),
            fill=theme.rgba("surface"),
            outline=theme.rgba("grid"),
            width=max(self.px(1.5), 1.0),
        )
        return view.inset(self.space("lg"))

    def pill(self, box, fill, outline=None, width: float = 1) -> None:
        """胶囊。圆角等于高度的一半。"""
        self.round_rect(box, box[3] / 2, fill=fill, outline=outline, width=width)

    def draw_pill_label(
        self,
        text: str,
        pos: tuple[float, float],
        *,
        role: str = "label",
        fill,
        text_color: tuple[int, int, int] | None = None,
        anchor: str = "mm",
        pad_x: float | None = None,
        pad_y: float | None = None,
        outline=None,
        width: float = 1.0,
        max_width: float | None = None,
    ) -> tuple[float, float, float, float]:
        """按真实字形宽度画一枚胶囊，文字只画一次并光学居中。"""
        if not text:
            return (pos[0], pos[1], 0, 0)
        if contains_emoji(text):
            raise RenderError(f"镜头 {self.shot_id} 的文字含有表情符号，不能画到画面上")
        spec = self.theme.role(role)
        size = max(self.px(self.theme.min_size()), self.px(spec["size"]))
        weight = int(spec["weight"])
        if pad_x is None:
            pad_x = max(self.space("lg"), size * 0.85)
        if pad_y is None:
            pad_y = max(self.space("sm"), size * 0.42)
        lines = self._wrap_lines(text, size, weight, max_width)
        if lines is None:
            limit = "未限制" if max_width is None else f"{max_width:.1f}"
            raise RenderError(
                f"镜头 {self.shot_id} 的文字在最小字号 {self.theme.min_size()}px 下仍超出可用宽度 {limit}：{text}"
            )
        layouts = [self._layout_line(line, size, weight) for line in lines]
        text_w = max(item[0] for item in layouts) / self.ss
        text_h = sum(item[1] + item[2] for item in layouts) / self.ss
        pill_w = text_w + 2 * pad_x
        pill_h = text_h + 2 * pad_y
        x, y = pos
        if anchor[0] == "m":
            x -= pill_w / 2
        elif anchor[0] == "r":
            x -= pill_w
        if len(anchor) > 1 and anchor[1] == "m":
            y -= pill_h / 2
        elif len(anchor) > 1 and anchor[1] == "b":
            y -= pill_h
        self.pill((x, y, pill_w, pill_h), fill, outline=outline, width=width)
        self.draw_text(
            text,
            (x + pill_w / 2, y + pill_h / 2),
            role=role,
            color=text_color or self.text_on(tuple(fill[:3])),
            anchor="mm",
            max_width=max_width,
        )
        return (x, y, pill_w, pill_h)

    def text_on(self, color: tuple[int, int, int]) -> tuple[int, int, int]:
        """浅色底用深字，深色底用浅字，避免胶囊上的字糊掉。"""

        def lum(sample: tuple[int, int, int]) -> float:
            return 0.2126 * sample[0] + 0.7152 * sample[1] + 0.0722 * sample[2]

        if lum(color) > 150:
            bg, ink = self.theme.rgb("bg"), self.theme.rgb("ink")
            return bg if lum(bg) < lum(ink) else ink
        return self.theme.rgb("onColor")

    def glossy_dot(self, cx: float, cy: float, radius: float, color: tuple[int, int, int]) -> None:
        """带高光的圆点，用来表示被搬运的粒子。"""
        if radius <= 0:
            return
        self.circle(cx, cy, radius, (*color, 255))
        highlight = self.theme.rgb("highlight")
        self.circle(cx - radius * 0.28, cy - radius * 0.3, radius * 0.28, (*highlight, 220))

    def circle(self, cx, cy, radius, fill=None, outline=None, width: float = 1) -> None:
        stroke = max(1, int(round(width * self.ss))) if outline else 0
        x0, y0 = (cx - radius) * self.ss, (cy - radius) * self.ss
        x1, y1 = (cx + radius) * self.ss, (cy + radius) * self.ss

        def paint(draw, ox, oy):
            draw.ellipse((x0 - ox, y0 - oy, x1 - ox, y1 - oy), fill=_rgba(fill), outline=_rgba(outline), width=stroke or 1)

        self._blend((x0, y0, x1, y1), paint, pad=stroke + 2)

    def glow_circle(self, cx, cy, radius, color: tuple[int, int, int], alpha: float = 0.4) -> None:
        """光晕圆。在小图上模糊后再贴回，避免整帧模糊。"""
        pad = radius * 0.85
        span = radius + pad
        size = max(4, int(round(span * 2 * self.ss)))
        overlay = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay, "RGBA")
        inset = pad * self.ss
        rad = radius * self.ss
        draw.ellipse((inset, inset, inset + 2 * rad, inset + 2 * rad), fill=(*color, int(alpha * 255)))
        overlay = overlay.filter(ImageFilter.GaussianBlur(radius=max(1, rad * 0.45)))
        self._paste(overlay, cx * self.ss - size / 2, cy * self.ss - size / 2)

    def polyline(self, points, color, width: float) -> None:
        if len(points) < 2:
            return
        pts = [(point[0] * self.ss, point[1] * self.ss) for point in points]
        stroke = max(1, int(round(width * self.ss)))
        fill = _rgba(color)
        xs = [point[0] for point in pts]
        ys = [point[1] for point in pts]

        def paint(draw, ox, oy):
            shifted = [(point[0] - ox, point[1] - oy) for point in pts]
            draw.line(shifted, fill=fill, width=stroke, joint="curve")
            radius = stroke / 2
            for px, py in (shifted[0], shifted[-1]):
                draw.ellipse((px - radius, py - radius, px + radius, py + radius), fill=fill)

        self._blend((min(xs), min(ys), max(xs), max(ys)), paint, pad=stroke + 2)

    def line(self, start, end, color, width: float) -> None:
        self.polyline((start, end), color, width)

    def dashed_line(self, start, end, color, width: float, dash: float, gap: float) -> None:
        length = math.hypot(end[0] - start[0], end[1] - start[1])
        if length < 1 or dash <= 0:
            return
        ux, uy = (end[0] - start[0]) / length, (end[1] - start[1]) / length
        pos = 0.0
        while pos < length:
            stop = min(length, pos + dash)
            self.line((start[0] + ux * pos, start[1] + uy * pos), (start[0] + ux * stop, start[1] + uy * stop), color, width)
            pos = stop + gap

    def polygon(self, points, fill) -> None:
        if len(points) < 3:
            return
        pts = [(point[0] * self.ss, point[1] * self.ss) for point in points]
        xs = [point[0] for point in pts]
        ys = [point[1] for point in pts]
        color = _rgba(fill)

        def paint(draw, ox, oy):
            draw.polygon([(point[0] - ox, point[1] - oy) for point in pts], fill=color)

        self._blend((min(xs), min(ys), max(xs), max(ys)), paint, pad=2)

    def hatch(self, box, color, spacing: float | None = None, width: float | None = None) -> None:
        """矩形内的斜纹。"""
        x, y, w, h = box
        spacing = spacing or self.px(10)
        width = width or self.px(1.5)
        dw, dh = max(1, int(round(w * self.ss))), max(1, int(round(h * self.ss)))
        overlay = Image.new("RGBA", (dw, dh), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay, "RGBA")
        fill = color if len(color) == 4 else (*color, 180)
        step = max(2.0, spacing * self.ss)
        stroke = max(1, int(round(width * self.ss)))
        count = int((dw + dh) / step) + 2
        for index in range(count):
            start = -dh + index * step
            draw.line([(start, dh), (start + dh, 0)], fill=fill, width=stroke)
        self._paste(overlay, x * self.ss, y * self.ss)

    def arrow(self, start, end, color, width: float, head: float | None = None) -> None:
        self.line(start, end, color, width)
        angle = math.atan2(end[1] - start[1], end[0] - start[0])
        head = head if head is not None else max(width * 4.5, self.px(10))
        left = (end[0] + head * math.cos(angle + 2.6), end[1] + head * math.sin(angle + 2.6))
        right = (end[0] + head * math.cos(angle - 2.6), end[1] + head * math.sin(angle - 2.6))
        self.polyline((left, end, right), color, width)

    def check_mark(self, box, color, width: float | None = None) -> None:
        x, y, w, h = box
        width = width or max(self.px(3), w * 0.12)
        self.polyline(
            ((x + 0.18 * w, y + 0.52 * h), (x + 0.42 * w, y + 0.76 * h), (x + 0.82 * w, y + 0.28 * h)),
            color,
            width,
        )

    def cross_mark(self, box, color, width: float | None = None) -> None:
        x, y, w, h = box
        width = width or max(self.px(3), w * 0.12)
        m = 0.24
        self.line((x + m * w, y + m * h), (x + (1 - m) * w, y + (1 - m) * h), color, width)
        self.line((x + (1 - m) * w, y + m * h), (x + m * w, y + (1 - m) * h), color, width)

    def vertical_wash(self, box, top: tuple[int, int, int], alpha: float) -> None:
        """自上而下淡出的色罩，底部回到透明，好让背景角色色露出来。"""
        x, y, w, h = box
        dw, dh = max(1, int(round(w * self.ss))), max(1, int(round(h * self.ss)))
        rgb = np.empty((dh, dw, 3), dtype=np.float32)
        rgb[:] = top
        fade = np.linspace(alpha * 255, 0, dh, dtype=np.float32)
        alpha_ch = np.repeat(fade[:, None], dw, axis=1)[:, :, None]
        arr = np.concatenate([rgb, alpha_ch], axis=2)
        overlay = Image.fromarray(np.ascontiguousarray(arr.astype(np.uint8)), "RGBA")
        self._paste(overlay, x * self.ss, y * self.ss)

    def draw_icon(self, icon_id: str, x: float, y: float, size: float, color: tuple[int, int, int]) -> None:
        """把 assets/icons/svg 里的受控线标按主题色画到 (x, y)，尺寸是逻辑像素。"""
        sprite = self.icons.sprite(icon_id, max(8, int(round(size * self.ss))), color)
        self._paste(sprite, x * self.ss, y * self.ss)

    def draw_text(
        self,
        text: str,
        xy: tuple[float, float],
        *,
        role: str = "body",
        color: tuple[int, int, int] | None = None,
        anchor: str = "lt",
        max_width: float | None = None,
    ) -> tuple[float, float, float, float]:
        if not text:
            return (xy[0], xy[1], 0, 0)
        if contains_emoji(text):
            raise RenderError(f"镜头 {self.shot_id} 的文字含有表情符号，不能画到画面上")
        if self.auditor is not None:
            self.auditor.observe(self.shot_id, text, role=role)
        spec = self.theme.role(role)
        floor = self.px(self.theme.min_size())
        size = max(floor, self.px(spec["size"]))
        weight = int(spec["weight"])
        lines = self._wrap_lines(text, size, weight, max_width)
        if lines is None and size > floor + 0.01:
            best = None
            lo, hi = floor, size
            for _ in range(16):
                mid = (lo + hi) / 2
                attempt = self._wrap_lines(text, mid, weight, max_width)
                if attempt is not None:
                    best = (mid, attempt)
                    lo = mid
                else:
                    hi = mid
                if hi - lo < 0.25:
                    break
            if best is not None:
                size, lines = best
        if lines is None:
            limit = "未限制" if max_width is None else f"{max_width:.1f}"
            raise RenderError(
                f"镜头 {self.shot_id} 的文字在最小字号 {self.theme.min_size()}px 下仍超出可用宽度 {limit}：{text}"
            )
        layouts = [self._layout_line(line, size, weight) for line in lines]
        total_w = max(item[0] for item in layouts) / self.ss
        total_h = sum(item[1] + item[2] for item in layouts) / self.ss
        x, y = xy
        if anchor[0] == "m":
            x -= total_w / 2
        elif anchor[0] == "r":
            x -= total_w
        if len(anchor) > 1 and anchor[1] == "m":
            y -= total_h / 2
        elif len(anchor) > 1 and anchor[1] == "b":
            y -= total_h
        fill = (*(color or self.theme.rgb("ink")), 255)
        cursor_y = y * self.ss
        ops = []
        min_x = min_y = 1e9
        max_x = max_y = -1e9
        for line_w, ascent, descent, pieces in layouts:
            if anchor[0] == "m":
                cursor = (xy[0] - line_w / self.ss / 2) * self.ss
            elif anchor[0] == "r":
                cursor = (xy[0] - line_w / self.ss) * self.ss
            else:
                cursor = xy[0] * self.ss
            baseline = cursor_y + ascent
            min_y = min(min_y, cursor_y)
            max_y = max(max_y, cursor_y + ascent + descent)
            for (run, _), font, width in pieces:
                ops.append((cursor, baseline, run, font))
                min_x = min(min_x, cursor)
                max_x = max(max_x, cursor + width)
                cursor += width
            cursor_y += ascent + descent

        if ops:
            def paint(draw, ox, oy):
                for cursor, baseline, run, font in ops:
                    draw.text((cursor - ox, baseline - oy), run, font=font, fill=fill, anchor="ls")

            self._blend((min_x, min_y, max_x, max_y), paint, pad=4)
        return (x, y, total_w, total_h)

    def draw_glyph_center(self, text: str, cx: float, cy: float, diameter: float, color: tuple[int, int, int], weight: int = 700) -> None:
        """按字形边界框把文字缩进圆内，并让边界框的中心对准圆心。"""
        if not text:
            return
        if contains_emoji(text):
            raise RenderError(f"镜头 {self.shot_id} 的文字含有表情符号，不能画到画面上")
        if self.auditor is not None:
            self.auditor.observe(self.shot_id, text, role="label")
        limit = max(4.0, diameter * 0.58) * self.ss
        size = max(4.0, diameter * 0.62)
        runs = split_runs(text)
        fonts = [self._font(script, weight, size) for _, script in runs]
        for _ in range(8):
            extent = self._ink_extent(runs, fonts)
            if extent[0] <= limit and extent[1] <= limit:
                break
            size *= 0.88
            fonts = [self._font(script, weight, size) for _, script in runs]
        pieces = []
        cursor = 0.0
        top = 1e9
        bottom = -1e9
        right = 0.0
        for (run, _), font in zip(runs, fonts):
            box = font.getbbox(run, anchor="ls")
            pieces.append((run, font, cursor, box))
            top = min(top, box[1])
            bottom = max(bottom, box[3])
            right = max(right, cursor + box[2])
            cursor += box[2] - box[0]
        shift_x = cx * self.ss - right / 2
        shift_y = cy * self.ss - (top + bottom) / 2
        fill = (*color, 255)

        def paint(draw, ox, oy):
            for run, font, offset, _box in pieces:
                draw.text((shift_x + offset - ox, shift_y - oy), run, font=font, fill=fill, anchor="ls")

        self._blend((shift_x, shift_y + top, shift_x + right, shift_y + bottom), paint, pad=4)

    def _ink_extent(self, runs, fonts) -> tuple[float, float]:
        width = 0.0
        top = 1e9
        bottom = -1e9
        for (run, _), font in zip(runs, fonts):
            box = font.getbbox(run, anchor="ls")
            width += box[2] - box[0]
            top = min(top, box[1])
            bottom = max(bottom, box[3])
        return width, bottom - top

    def export(self) -> Image.Image:
        out = self.image
        if self.ss != 1:
            out = out.resize((self.w, self.h), Image.Resampling.LANCZOS)
        if self.transparent:
            return out
        return out.convert("RGB")

    def _text_width(self, text: str, size: float, weight: int) -> float:
        width, _ascent, _descent, _pieces = self._layout_line(text, size, weight)
        return width / self.ss

    def _wrap_lines(self, text: str, size: float, weight: int, max_width: float | None) -> list[str] | None:
        """在当前字号下换行。某个不可拆片段仍然超宽时返回 None，交给调用方决定是否收到最小字号。"""
        if max_width is None:
            return [text]
        if max_width <= 0:
            return None
        if self._text_width(text, size, weight) <= max_width + 0.01:
            return [text]
        lines: list[str] = []
        current = ""
        for token in wrap_tokens(text):
            if token.isspace():
                if not current:
                    continue
                trial = current + token
                if self._text_width(trial, size, weight) <= max_width + 0.01:
                    current = trial
                else:
                    lines.append(current.rstrip())
                    current = ""
                continue
            trial = current + token
            if self._text_width(trial, size, weight) <= max_width + 0.01:
                current = trial
                continue
            if current.strip():
                lines.append(current.rstrip())
                current = token
            else:
                current = token
            if self._text_width(current, size, weight) > max_width + 0.01:
                return None
        if current.strip():
            lines.append(current.rstrip())
        return lines or None

    def _layout_line(self, text: str, size: float, weight: int):
        runs = split_runs(text)
        if not runs:
            return 0.0, 1, 0, []
        fonts = [self._font(script, weight, size) for _, script in runs]
        widths, ascent, descent = self._measure(runs, fonts)
        pieces = list(zip(runs, fonts, widths))
        return sum(widths), ascent, descent, pieces

    def _measure(self, runs, fonts):
        widths = []
        ascent = 1
        descent = 0
        for (run, _), font in zip(runs, fonts):
            widths.append(self.draw.textlength(run, font=font))
            up, down = font.getmetrics()
            ascent = max(ascent, up)
            descent = max(descent, down)
        return widths, ascent, descent

    def _font(self, script: str, weight: int, size: float):
        face = self.theme.font(script, weight)
        px = max(1, int(round(size * self.ss)))
        key = (face.path, face.index, px, face.weight, face.variable)
        cached = self._fonts.get(key)
        if cached is not None:
            return cached
        try:
            font = ImageFont.truetype(face.path, size=px, index=face.index)
        except OSError:
            font = ImageFont.truetype(face.path, size=px, index=0)
        if face.variable:
            try:
                font.set_variation_by_axes([int(face.weight)])
            except Exception:
                pass
        self._fonts[key] = font
        return font

    def _blend(self, box, paint, pad: float = 2) -> None:
        """在透明层上画，再按 alpha 叠回。ImageDraw 直接写入会丢掉半透明，导出 RGB 后变成实色。"""
        x0 = max(0, int(math.floor(min(box[0], box[2]) - pad)))
        y0 = max(0, int(math.floor(min(box[1], box[3]) - pad)))
        x1 = min(self.image.width, int(math.ceil(max(box[0], box[2]) + pad)) + 1)
        y1 = min(self.image.height, int(math.ceil(max(box[1], box[3]) + pad)) + 1)
        if x1 <= x0 or y1 <= y0:
            return
        overlay = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
        paint(ImageDraw.Draw(overlay, "RGBA"), x0, y0)
        self.image.alpha_composite(overlay, (x0, y0))

    def _paste(self, overlay: Image.Image, dx: float, dy: float) -> None:
        dx_i, dy_i = int(round(dx)), int(round(dy))
        ow, oh = overlay.size
        sx0, sy0 = max(0, -dx_i), max(0, -dy_i)
        sx1, sy1 = min(ow, self.image.width - dx_i), min(oh, self.image.height - dy_i)
        if sx1 <= sx0 or sy1 <= sy0:
            return
        piece = overlay.crop((sx0, sy0, sx1, sy1))
        self.image.alpha_composite(piece, (dx_i + sx0, dy_i + sy0))
