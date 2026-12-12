"""加载主题 JSON，合并 extends，并解析字体回退链。

中文默认 MiSans 的五档静态文件，拉丁字母与数字默认 Geist 可变字体的 wght 轴。
环境变量 REEL_FONT_DIR 或命令行 --font-dir 指向字体目录；留空时依次查找仓库内 fonts/ 与用户字体目录。
REEL_FONT_CJK、REEL_FONT_LATIN 仍可指向单个文件或家族名。找不到时中文回退 Noto Sans CJK SC，拉丁字母回退 Inter、DejaVu Sans。
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from .errors import RenderError
from .io import load_json, repo_root

COLOR_ROLES = (
    "bg",
    "surface",
    "ink",
    "sub",
    "grid",
    "primary",
    "primarySoft",
    "accent",
    "accentDark",
    "accentLight",
    "neutral",
    "neutralSoft",
    "neutralSofter",
    "secondary",
    "positive",
    "negative",
    "tint",
    "onColor",
    "highlight",
)
GENERIC_FAMILIES = {"sans-serif", "serif", "monospace", "system-ui", "ui-sans-serif"}
CJK_SAFETY = (
    "Noto Sans CJK SC",
    "Source Han Sans SC",
    "Noto Sans CJK",
    "WenQuanYi Micro Hei",
    "Droid Sans Fallback",
)
LATIN_SAFETY = ("DejaVu Sans", "Liberation Sans", "Nimbus Sans")
_WEIGHTS = {400: "regular", 500: "medium", 600: "semibold", 700: "bold", 800: "black"}
MISANS_FILES = {
    400: "MiSans-Regular.ttf",
    500: "MiSans-Medium.ttf",
    600: "MiSans-Semibold.ttf",
    700: "MiSans-Bold.ttf",
    800: "MiSans-Heavy.ttf",
}
GEIST_VARIABLE = "Geist-VariableFont_wght.ttf"


@dataclass(frozen=True)
class FontFace:
    path: str
    index: int = 0
    variable: bool = False
    weight: int = 400


def _norm(name: str) -> str:
    return "".join(name.casefold().split())


def _family_hit(requested: str, got: str) -> bool:
    wanted = _norm(requested)
    if not wanted:
        return False
    for part in re.split(r"[,/]", got):
        have = _norm(part)
        if have and (wanted in have or have in wanted):
            return True
    return False


@lru_cache(maxsize=256)
def _fc_match(family: str, weight: int) -> FontFace | None:
    if shutil.which("fc-match") is None:
        return None
    query = f"{family}:weight={_WEIGHTS.get(weight, 'regular')}:slant=roman"
    try:
        out = subprocess.check_output(
            ["fc-match", "-f", "%{family}\t%{file}\t%{index}", query],
            text=True,
            timeout=5,
            stderr=subprocess.DEVNULL,
        )
    except (subprocess.SubprocessError, OSError):
        return None
    family_got, file, index = (out.strip().split("\t") + ["", "", "0"])[:3]
    if not _family_hit(family, family_got) or not file or not Path(file).is_file():
        return None
    try:
        face_index = int(index or 0)
    except ValueError:
        face_index = 0
    return FontFace(file, face_index)


def font_directories() -> list[Path]:
    """REEL_FONT_DIR 优先，其次是仓库 fonts/ 与用户字体目录。"""
    found: list[Path] = []
    candidates: list[Path] = []
    env = os.environ.get("REEL_FONT_DIR", "").strip()
    if env:
        candidates.append(Path(env))
    candidates.append(repo_root() / "fonts")
    home = Path.home()
    candidates.append(home / ".local" / "share" / "fonts" / "custom")
    candidates.append(home / ".local" / "share" / "fonts")
    for path in candidates:
        if path.is_dir() and path not in found:
            found.append(path)
    return found


def find_font_file(name: str) -> Path | None:
    for directory in font_directories():
        direct = directory / name
        if direct.is_file():
            return direct
        matches = sorted(directory.rglob(name))
        if matches:
            return matches[0]
    return None


def _face_from_path(path: Path) -> FontFace:
    index = 0
    # Noto Sans CJK 的 TTC 里，简体中文通常是第 3 个面（下标 2）。
    if path.suffix.lower() in {".ttc", ".otc"} and "cjk" in path.name.casefold():
        index = 2
    return FontFace(str(path), index)


def _chain(script: str, fonts: dict) -> list[str]:
    block = fonts[script]
    names = [block["family"], *block.get("fallback", [])]
    env_name = "REEL_FONT_CJK" if script == "cjk" else "REEL_FONT_LATIN"
    env = os.environ.get(env_name, "").strip()
    if env:
        if Path(env).is_file():
            return [f"file:{env}"]
        names = [env, *names]
    cleaned = []
    for name in names:
        if name.startswith("file:") or name.casefold() not in GENERIC_FAMILIES:
            if name not in cleaned:
                cleaned.append(name)
    return cleaned


def deep_merge(base, child):
    """对象递归合并；数组和标量由子主题整个替换。extends 不进入结果。"""
    if isinstance(base, dict) and isinstance(child, dict):
        merged = dict(base)
        for key, value in child.items():
            if key == "extends":
                continue
            merged[key] = deep_merge(merged[key], value) if key in merged else value
        return merged
    return child


def load_catalog(root: Path | None = None, extra: list[Path] | None = None) -> dict[str, dict]:
    root = root or repo_root()
    paths: list[Path] = []
    paths.extend(sorted((root / "themes").glob("*.json")))
    examples = root / "examples" / "themes"
    if examples.is_dir():
        paths.extend(sorted(examples.glob("*.json")))
    overrides = root / "overrides" / "themes"
    if overrides.is_dir():
        paths.extend(sorted(overrides.glob("*.json")))
    paths.extend(extra or [])
    catalog: dict[str, dict] = {}
    for path in paths:
        data = load_json(path)
        if not isinstance(data, dict) or not isinstance(data.get("id"), str):
            raise RenderError(f"{path} 不是主题文件")
        catalog[data["id"]] = data
    return catalog


def resolve_theme(catalog: dict[str, dict], theme_id: str, stack: tuple[str, ...] = ()) -> dict:
    if theme_id in stack:
        raise RenderError("主题循环继承：" + " -> ".join((*stack, theme_id)))
    if theme_id not in catalog:
        raise RenderError(f"找不到主题 {theme_id}")
    current = catalog[theme_id]
    parent = current.get("extends")
    if parent in (None, ""):
        resolved = dict(current)
        resolved.pop("extends", None)
        return resolved
    if not isinstance(parent, str):
        raise RenderError(f"{theme_id} 的 extends 不合法")
    resolved = deep_merge(resolve_theme(catalog, parent, stack + (theme_id,)), current)
    resolved.pop("extends", None)
    resolved["id"] = current.get("id", theme_id)
    return resolved


class Theme:
    """合并继承之后的主题。取色只通过角色名。"""

    def __init__(self, resolved: dict, overlay_id: str | None = None):
        missing = [name for name in COLOR_ROLES if name not in resolved.get("colors", {})]
        if missing:
            raise RenderError(f"主题 {resolved.get('id')} 缺少色彩角色：{', '.join(missing)}")
        for key in ("fonts", "typography", "spacing", "space", "stroke", "motion", "aspects"):
            if key not in resolved:
                raise RenderError(f"主题 {resolved.get('id')} 合并后缺少 {key}")
        self.raw = resolved
        self.id = resolved["id"]
        self.overlay_id = overlay_id
        self._fonts: dict[tuple[str, int], FontFace] = {}

    @classmethod
    def load(cls, theme_id: str, override: Path | None = None, root: Path | None = None) -> "Theme":
        root = root or repo_root()
        extra = [override] if override else []
        catalog = load_catalog(root, extra)
        overlay_id = None
        if override:
            data = load_json(override)
            if theme_id and theme_id in catalog and data.get("id") != theme_id:
                base = resolve_theme(catalog, theme_id)
                merged = deep_merge(base, data)
                merged.pop("extends", None)
                merged["id"] = theme_id
                overlay_id = data.get("id")
                return cls(merged, overlay_id)
            theme_id = theme_id or data.get("id")
        if not theme_id:
            raise RenderError("没有指定主题")
        return cls(resolve_theme(catalog, theme_id), overlay_id)

    def rgb(self, role: str) -> tuple[int, int, int]:
        if role not in COLOR_ROLES:
            raise RenderError(f"不是色彩角色：{role}")
        text = self.raw["colors"][role]
        return (int(text[1:3], 16), int(text[3:5], 16), int(text[5:7], 16))

    def rgba(self, role: str, alpha: float = 1.0) -> tuple[int, int, int, int]:
        red, green, blue = self.rgb(role)
        return (red, green, blue, max(0, min(255, int(round(alpha * 255)))))

    def role(self, name: str) -> dict:
        roles = self.raw["typography"]["roles"]
        if name not in roles:
            raise RenderError(f"未知文字层级 {name}")
        return roles[name]

    def frame(self, aspect: str) -> dict:
        frames = self.raw["aspects"]
        if aspect not in frames:
            raise RenderError(f"不支持的画幅 {aspect}")
        return frames[aspect]

    def seconds(self, tier: str) -> int:
        tiers = self.raw["motion"]["tiers"]
        if tier not in tiers:
            raise RenderError(f"未知时长档 {tier}")
        return int(tiers[tier])

    def min_size(self) -> int:
        return int(self.raw.get("typography", {}).get("minSizePx", 24))

    def space(self, step: str) -> int:
        table = self.raw["spacing"]
        if step not in table:
            raise RenderError(f"未知间距阶梯 {step}")
        return int(table[step])

    def font(self, script: str, weight: int) -> FontFace:
        weight = int(weight)
        key = (script, weight)
        cached = self._fonts.get(key)
        if cached:
            return cached
        block = self.raw["fonts"][script]
        located = self._font_from_directory(script, weight, block)
        if located is not None:
            self._fonts[key] = located
            return located
        safety = CJK_SAFETY if script == "cjk" else LATIN_SAFETY
        for name in [*_chain(script, self.raw["fonts"]), *safety]:
            if name.startswith("file:"):
                face = _face_from_path(Path(name[5:]))
                self._fonts[key] = face
                return face
            face = _fc_match(name, int(weight))
            if face is not None:
                self._fonts[key] = face
                return face
        kind = "中文" if script == "cjk" else "拉丁字母"
        raise RenderError(
            f"找不到{kind}字体。可设置 REEL_FONT_DIR，或安装 Noto Sans CJK / DejaVu Sans。"
        )

    def _font_from_directory(self, script: str, weight: int, block: dict) -> FontFace | None:
        if script == "latin":
            filename = str(block.get("variable") or GEIST_VARIABLE)
            hit = find_font_file(filename)
            if hit is not None:
                return FontFace(str(hit), 0, True, weight)
            return None
        files = block.get("files") if isinstance(block.get("files"), dict) else {}
        filename = str(files.get(str(weight)) or MISANS_FILES.get(weight, ""))
        if not filename:
            return None
        hit = find_font_file(filename)
        if hit is None:
            return None
        return FontFace(str(hit), 0, False, weight)
