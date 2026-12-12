"""FFmpeg 视频封装、抽帧条和多图拼版。

成片使用 H.264、yuv420p、+faststart。透明叠加使用 VP9 的 yuva420p。
这两种视频都不入库。
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .errors import RenderError


def _even(value: int) -> int:
    value = max(2, int(value))
    return value if value % 2 == 0 else value + 1


class VideoWriter:
    def __init__(self, path, width: int, height: int, fps: int, alpha: bool = False):
        ffmpeg = shutil.which("ffmpeg")
        if not ffmpeg:
            raise RenderError("未找到 ffmpeg，无法编码视频")
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.width = _even(width)
        self.height = _even(height)
        self.fps = fps
        self.alpha = alpha
        if alpha:
            codec = ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-auto-alt-ref", "0", "-b:v", "2M"]
            pix = "rgba"
        else:
            codec = ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-crf", "20"]
            pix = "rgb24"
        cmd = [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            pix,
            "-s",
            f"{self.width}x{self.height}",
            "-r",
            str(fps),
            "-i",
            "pipe:0",
            "-an",
            *codec,
            str(self.path),
        ]
        self.proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        self._mode = "RGBA" if alpha else "RGB"

    def write(self, image: Image.Image) -> None:
        frame = image.convert(self._mode)
        if frame.size != (self.width, self.height):
            frame = frame.resize((self.width, self.height), Image.Resampling.LANCZOS)
        try:
            self.proc.stdin.write(frame.tobytes())
        except BrokenPipeError as exc:
            err = self.proc.stderr.read().decode("utf-8", "replace")
            raise RenderError(f"ffmpeg 提前退出：{err.strip()}") from exc

    def close(self) -> None:
        if self.proc.stdin:
            self.proc.stdin.close()
        err = self.proc.stderr.read().decode("utf-8", "replace") if self.proc.stderr else ""
        code = self.proc.wait()
        if code != 0:
            raise RenderError(f"ffmpeg 编码失败：{err.strip() or code}")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        if exc_type is None:
            self.close()
        else:
            try:
                if self.proc.stdin:
                    self.proc.stdin.close()
                self.proc.kill()
            except OSError:
                pass
        return False


def make_strip(images: list[Image.Image], path, height: int = 180, gap: int = 6, bg: tuple[int, int, int] = (0, 0, 0)) -> Path:
    """把若干帧缩放到同一高度后横向拼成一条。"""
    if not images:
        raise RenderError("抽帧条没有画面")
    frames = []
    for image in images:
        ratio = height / image.height
        frames.append(image.convert("RGB").resize((max(1, int(image.width * ratio)), height), Image.Resampling.LANCZOS))
    width = sum(frame.width for frame in frames) + gap * (len(frames) - 1)
    sheet = Image.new("RGB", (width, height), bg)
    x = 0
    for frame in frames:
        sheet.paste(frame, (x, 0))
        x += frame.width + gap
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    _save(sheet, dest)
    return dest


def contact_sheet(
    images: list[Image.Image],
    path,
    columns: int,
    bg: tuple[int, int, int] = (248, 247, 244),
    gap: int = 12,
    labels: list[str] | None = None,
    label_color: tuple[int, int, int] = (31, 41, 55),
    font: ImageFont.ImageFont | None = None,
) -> Path:
    """多图拼版。labels 与 images 一一对应，画在每格下方。"""
    if not images:
        raise RenderError("拼版没有画面")
    columns = max(1, columns)
    cell_w = max(image.width for image in images)
    cell_h = max(image.height for image in images)
    label_h = 36 if labels else 0
    font = font or ImageFont.load_default()
    rows = (len(images) + columns - 1) // columns
    width = columns * cell_w + gap * (columns + 1)
    height = rows * (cell_h + label_h) + gap * (rows + 1)
    sheet = Image.new("RGB", (width, height), bg)
    draw = ImageDraw.Draw(sheet)
    for index, image in enumerate(images):
        col, row = index % columns, index // columns
        x = gap + col * (cell_w + gap) + (cell_w - image.width) // 2
        y = gap + row * (cell_h + label_h + gap)
        sheet.paste(image.convert("RGB"), (x, y))
        if labels and index < len(labels):
            draw.text((gap + col * (cell_w + gap), y + cell_h + 6), labels[index], fill=label_color, font=font)
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    _save(sheet, dest)
    return dest


def _save(image: Image.Image, path: Path) -> None:
    suffix = path.suffix.lower()
    if suffix == ".webp":
        image.save(path, "WEBP", quality=80, method=6)
    elif suffix in {".jpg", ".jpeg"}:
        image.convert("RGB").save(path, "JPEG", quality=85)
    else:
        image.save(path, "PNG")
