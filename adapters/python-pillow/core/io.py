"""读写仓库里的 JSON，并定位仓库根目录。"""

from __future__ import annotations

import json
from pathlib import Path

from .errors import RenderError


def repo_version(root: Path | None = None) -> str:
    """读取根目录 VERSION。仓库版本只放这一处。"""
    root = root or repo_root()
    path = root / "VERSION"
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RenderError(f"无法读取 VERSION：{exc}") from exc
    if text.startswith("\ufeff"):
        raise RenderError("VERSION 不允许 UTF-8 BOM")
    version = text.strip()
    if not version or any(char.isspace() for char in version):
        raise RenderError("VERSION 必须是单行版本号")
    return version


def repo_root() -> Path:
    here = Path(__file__).resolve()
    for candidate in here.parents:
        if (candidate / "themes" / "editorial-light.json").is_file() and (candidate / "adapters" / "interface.md").is_file():
            return candidate
    raise RenderError("找不到 reel-system 仓库根目录")


def load_json(path: Path):
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise RenderError(f"无法读取 {path}：{exc}") from exc
    if text.startswith("\ufeff"):
        raise RenderError(f"{path} 不允许 UTF-8 BOM")

    def pairs(items):
        obj = {}
        for key, value in items:
            if key in obj:
                raise RenderError(f"{path.name} 有重复键 {key}")
            obj[key] = value
        return obj

    try:
        return json.loads(text, object_pairs_hook=pairs)
    except json.JSONDecodeError as exc:
        raise RenderError(f"{path} 不是合法 JSON：{exc}") from exc


def dump_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
