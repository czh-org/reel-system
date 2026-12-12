#!/usr/bin/env python3
"""生成双主题标准拼版样片。

输出：

- golden/editorial-light-contact-sheet.webp
- golden/dark-tech-contact-sheet.webp

两张都是 9:16 单元格，单文件小于 256 KiB。成片视频不入库。

必须实际加载 MiSans 与 Geist。落到 Noto、DejaVu 或其他回退字体时直接失败。
结构校验不跑这个脚本，因此没有这两套字体也能跑 checks/run_all.py。
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from PIL import Image, ImageDraw, ImageFont

from core.canvas import IconLibrary
from core.engine import render_frame
from core.io import repo_root
from core.theme import Theme
from core.validate import load_case

# 代表性帧：数据图取落定，排队和机制取故事最清楚的时刻。
PANELS = [
    ("circadian-arc", "default", 1.0, "昼夜节律"),
    ("curve-compare", "default", 1.0, "双曲线对比"),
    ("bar-compare", "multiplier", 1.0, "倍数柱"),
    ("bar-compare", "stacked", 1.0, "堆叠利用率"),
    ("particle-ratio", "default", 1.0, "粒子占比"),
    ("iso-queue", "default", 0.22, "等轴排队"),
    ("checklist-cards", "default", 1.0, "步骤清单"),
    ("mechanisms", "channel-transport", 0.45, "通道运输"),
    ("mechanisms", "shell-assembly", 0.85, "双层组装"),
    ("mechanisms", "barrier-crossing", 0.5, "屏障通过"),
    ("mechanisms", "structure-compare", 0.8, "结构对照"),
    ("mechanisms", "micro-view", 0.7, "显微视野"),
]
COLUMNS = 4
PIXEL_SCALE = 0.56
DURATION = 6.0
LIMIT = 240 * 1024


def assert_brand_fonts(theme: Theme) -> None:
    """标准样片只接受 MiSans 与 Geist。回退字体不能悄悄进 golden/。"""
    expected = (("cjk", "MiSans", "中文"), ("latin", "Geist", "拉丁字母"))
    banned = ("noto", "dejavu", "liberation", "droid", "wenquanyi")
    for script, marker, label in expected:
        face = theme.font(script, 700)
        name = Path(face.path).name
        folded = name.casefold()
        if marker.casefold() not in folded or any(item in folded for item in banned):
            raise SystemExit(
                f"标准样片必须加载 {marker}，当前{label}字体是 {name}。"
                "请用 REEL_FONT_DIR 指向含 MiSans 五档与 Geist 可变字体的目录。"
            )


def _font(theme: Theme, weight: int, size: int) -> ImageFont.FreeTypeFont:
    face = theme.font("cjk", weight)
    return ImageFont.truetype(face.path, size=size, index=face.index)


def _panels(theme: Theme, icons: IconLibrary) -> list[tuple[Image.Image, str]]:
    frames = []
    for component, case, fraction, label in PANELS:
        image = render_frame(
            theme,
            "9:16",
            component,
            load_case(component, case),
            DURATION * fraction,
            DURATION,
            pixel_scale=PIXEL_SCALE,
            supersample=2,
            icons=icons,
            shot_id=case,
        )
        frames.append((image.convert("RGB"), label))
    return frames


def _compose(theme: Theme, icons: IconLibrary, frames: list[tuple[Image.Image, str]]) -> Image.Image:
    bg = theme.rgb("bg")
    ink = theme.rgb("ink")
    sub = theme.rgb("sub")
    grid = theme.rgb("grid")
    gap = 16
    pad = 28
    label_h = 36
    header_h = 84
    cell_w = max(image.width for image, _ in frames)
    cell_h = max(image.height for image, _ in frames)
    rows = (len(frames) + COLUMNS - 1) // COLUMNS
    width = pad * 2 + COLUMNS * cell_w + gap * (COLUMNS - 1)
    icon_size = 40
    icon_gap = 14
    icon_row_h = 78
    height = pad + header_h + rows * (cell_h + label_h) + gap * (rows - 1) + icon_row_h + pad
    sheet = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(sheet)
    title_font = _font(theme, 700, 36)
    sub_font = _font(theme, 400, 20)
    label_font = _font(theme, 500, 22)
    draw.text((pad, pad), theme.raw["name"]["zh"], fill=ink, font=title_font)
    draw.text((pad, pad + 46), "标准样片 · 画幅 9:16", fill=sub, font=sub_font)
    top = pad + header_h
    for index, (image, label) in enumerate(frames):
        col, row = index % COLUMNS, index // COLUMNS
        x = pad + col * (cell_w + gap)
        y = top + row * (cell_h + label_h + gap)
        sheet.paste(image, (x, y))
        draw.rectangle((x, y, x + image.width - 1, y + image.height - 1), outline=grid, width=2)
        draw.text((x, y + image.height + 8), label, fill=ink, font=label_font)
    icon_y = height - pad - icon_size
    draw.text((pad, icon_y - 30), "受控图标", fill=sub, font=sub_font)
    for index, icon_id in enumerate(icons.ids):
        sprite = icons.sprite(icon_id, icon_size, ink).convert("RGBA")
        x = pad + index * (icon_size + icon_gap)
        if x + icon_size > width - pad:
            break
        sheet.paste(sprite, (x, icon_y), sprite)
    return sheet


def _save(image: Image.Image, path: Path) -> None:
    current = image
    for quality in (78, 70, 62, 54):
        current.save(path, "WEBP", quality=quality, method=6)
        if path.stat().st_size <= LIMIT:
            return
    while path.stat().st_size > LIMIT and current.width > 900:
        current = current.resize((int(current.width * 0.88), int(current.height * 0.88)), Image.Resampling.LANCZOS)
        current.save(path, "WEBP", quality=60, method=6)
    if path.stat().st_size > LIMIT:
        raise SystemExit(f"{path.name} 仍超过 256 KiB")


def main() -> int:
    root = repo_root()
    icons = IconLibrary(root)
    out_dir = root / "golden"
    out_dir.mkdir(exist_ok=True)
    for theme_id in ("editorial-light", "dark-tech"):
        theme = Theme.load(theme_id, root=root)
        assert_brand_fonts(theme)
        sheet = _compose(theme, icons, _panels(theme, icons))
        dest = out_dir / f"{theme_id}-contact-sheet.webp"
        _save(sheet, dest)
        print(f"{dest.relative_to(root)}  {sheet.size[0]}×{sheet.size[1]}  {dest.stat().st_size // 1024} KiB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
