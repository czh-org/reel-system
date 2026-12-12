"""出片前再挡一次：主题、场景、组件参数、图标和时长档。

本地 overrides 不在公开仓库的检查范围内，所以适配器不能只依赖 checks/run_all.py。
"""

from __future__ import annotations

from pathlib import Path

from .canvas import contains_emoji
from .errors import RenderError
from .io import load_json, repo_root
from .theme import COLOR_ROLES

TIER_SECONDS = {"short": 3, "standard": 6, "long": 10}


def component_dirs(root: Path | None = None) -> dict[str, Path]:
    root = root or repo_root()
    found = {}
    for path in sorted((root / "components").rglob("schema.json")):
        found[path.parent.name] = path.parent
    return found


def load_schema(component: str, root: Path | None = None) -> dict:
    dirs = component_dirs(root)
    if component not in dirs:
        raise RenderError(f"未知组件 {component}")
    return load_json(dirs[component] / "schema.json")


def load_case(component: str, case_id: str, root: Path | None = None) -> dict:
    dirs = component_dirs(root)
    if component not in dirs:
        raise RenderError(f"未知组件 {component}")
    example = load_json(dirs[component] / "example.json")
    for case in example.get("cases", []):
        if case.get("id") == case_id:
            return case["params"]
    known = ", ".join(case.get("id", "") for case in example.get("cases", []))
    raise RenderError(f"{component} 没有用例 {case_id}。可选：{known}")


def icon_ids(root: Path | None = None) -> set[str]:
    root = root or repo_root()
    manifest = load_json(root / "assets" / "icons" / "manifest.json")
    return {icon["id"] for icon in manifest.get("icons", [])}


def _check_range(value, spec, path: str) -> None:
    if "minimum" in spec and value < spec["minimum"]:
        raise RenderError(f"{path} 小于 {spec['minimum']}")
    if "maximum" in spec and value > spec["maximum"]:
        raise RenderError(f"{path} 大于 {spec['maximum']}")


def _check_value(value, spec: dict, icons: set[str], path: str) -> None:
    kind = spec["type"]
    if kind == "string":
        if not isinstance(value, str):
            raise RenderError(f"{path} 必须是字符串")
        if contains_emoji(value):
            raise RenderError(f"{path} 含有表情符号")
        if "maxLength" in spec and len(value) > spec["maxLength"]:
            raise RenderError(f"{path} 超过 {spec['maxLength']} 个字符")
        if "minLength" in spec and len(value) < spec["minLength"]:
            raise RenderError(f"{path} 少于 {spec['minLength']} 个字符")
        if "enum" in spec and value not in spec["enum"]:
            raise RenderError(f"{path} 不在允许取值中")
    elif kind == "integer":
        if isinstance(value, bool) or not isinstance(value, int):
            raise RenderError(f"{path} 必须是整数")
        _check_range(value, spec, path)
    elif kind == "number":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise RenderError(f"{path} 必须是数字")
        _check_range(value, spec, path)
    elif kind == "boolean":
        if not isinstance(value, bool):
            raise RenderError(f"{path} 必须是布尔值")
    elif kind == "color-role":
        if value not in COLOR_ROLES:
            raise RenderError(f"{path} 不是色彩角色")
    elif kind == "icon-id":
        if not isinstance(value, str) or value not in icons:
            raise RenderError(f"{path} 不是已登记图标")
        if "enum" in spec and value not in spec["enum"]:
            raise RenderError(f"{path} 不在组件允许的图标中")
    elif kind == "array":
        if not isinstance(value, list):
            raise RenderError(f"{path} 必须是数组")
        if "minItems" in spec and len(value) < spec["minItems"]:
            raise RenderError(f"{path} 少于 {spec['minItems']} 项")
        if "maxItems" in spec and len(value) > spec["maxItems"]:
            raise RenderError(f"{path} 多于 {spec['maxItems']} 项")
        item_spec = spec.get("items")
        if not isinstance(item_spec, dict):
            raise RenderError(f"{path} 缺少 items")
        seen = []
        for index, item in enumerate(value):
            _check_value(item, item_spec, icons, f"{path}[{index}]")
            field = spec.get("uniqueField")
            if field and isinstance(item, dict):
                marker = item.get(field)
                if marker in seen:
                    raise RenderError(f"{path}[{index}].{field} 重复")
                seen.append(marker)
    elif kind == "object":
        if not isinstance(value, dict):
            raise RenderError(f"{path} 必须是对象")
        _check_params(value, spec.get("fields", []), None, icons, path)
        if "sumFields" in spec and "sumEquals" in spec:
            total = sum(value[name] for name in spec["sumFields"])
            if abs(float(total) - float(spec["sumEquals"])) > 1e-6:
                joined = "+".join(spec["sumFields"])
                raise RenderError(f"{path} 的 {joined} 必须等于 {spec['sumEquals']}")
    else:
        raise RenderError(f"{path} 未知参数类型 {kind}")


def _check_params(obj, param_list, variants, icons: set[str], path: str) -> None:
    if not isinstance(obj, dict):
        raise RenderError(f"{path} 必须是对象")
    by_name = {}
    for spec in param_list:
        name = spec.get("name")
        if name:
            by_name[name] = spec
    if variants:
        chosen = obj.get("variant")
        active = next((item for item in variants if item["id"] == chosen), None)
        if active is None:
            raise RenderError(f"{path}.variant 不在变体列表中")
        allowed = set(active["allows"])
        required = set(active["required"])
    else:
        allowed = set(by_name)
        required = {spec["name"] for spec in param_list if spec.get("required") and spec.get("name")}
    for key in obj:
        if key not in by_name:
            raise RenderError(f"{path}.{key} 未在 schema 中声明")
        if key not in allowed:
            raise RenderError(f"{path}.{key} 不属于当前变体")
    for name in sorted(required):
        if name not in obj:
            raise RenderError(f"{path}.{name} 缺少必填参数")
    for key, item in obj.items():
        if key in by_name and key in allowed:
            _check_value(item, by_name[key], icons, f"{path}.{key}")


def validate_params(component: str, params: dict, root: Path | None = None) -> dict:
    schema = load_schema(component, root)
    _check_params(params, schema.get("params", []), schema.get("variants"), icon_ids(root), component)
    return schema


def validate_scene(scene: dict, root: Path | None = None) -> None:
    root = root or repo_root()
    if not isinstance(scene, dict):
        raise RenderError("场景必须是对象")
    mode = scene.get("mode")
    if mode not in {"broll", "srt-package"}:
        raise RenderError("场景 mode 只能是 broll 或 srt-package")
    aspect = scene.get("aspect")
    if aspect not in {"9:16", "16:9", "1:1", "4:5"}:
        raise RenderError(f"不支持的画幅 {aspect}")
    if scene.get("fps") not in {24, 25, 30}:
        raise RenderError("fps 只能是 24、25 或 30")
    duration = scene.get("duration") or {}
    tier = duration.get("tier")
    seconds = duration.get("seconds")
    if TIER_SECONDS.get(tier) != seconds:
        raise RenderError("时长档位和秒数不一致：short=3、standard=6、long=10")
    if "icons" in scene and scene["icons"] != "assets/icons/manifest.json":
        raise RenderError("场景 icons 只能指向 assets/icons/manifest.json")
    packs = scene.get("compliance")
    if not isinstance(packs, list) or not packs:
        raise RenderError("场景必须点名至少一个合规包")
    from .compliance import load_packs

    load_packs(packs, root)
    icons = icon_ids(root)
    dirs = component_dirs(root)

    def check_shot(shot, require_time: bool, label: str) -> None:
        if not isinstance(shot, dict):
            raise RenderError(f"{label} 不是对象")
        if require_time and ("start" not in shot or "end" not in shot):
            raise RenderError(f"{label} 缺少 start 或 end")
        if not require_time and ("start" in shot or "end" in shot):
            raise RenderError(f"{label} 不要重复写时间")
        component = shot.get("component")
        if component not in dirs:
            raise RenderError(f"{label} 引用了未知组件 {component}")
        schema = load_schema(component, root)
        if aspect not in schema.get("aspects", []):
            raise RenderError(f"{component} 不支持画幅 {aspect}")
        if tier not in schema.get("durationTiers", []):
            raise RenderError(f"{component} 不支持时长档 {tier}")
        _check_params(shot.get("params"), schema.get("params", []), schema.get("variants"), icons, f"{label}.params")
        if require_time and not (0 <= shot["start"] < shot["end"] <= seconds):
            raise RenderError(f"{label} 的时间超出成片时长")

    if mode == "broll":
        shots = scene.get("shots")
        if not isinstance(shots, list) or not shots:
            raise RenderError("broll 场景缺少 shots")
        for index, shot in enumerate(shots):
            check_shot(shot, True, f"shots[{index}]")
    else:
        cues = scene.get("cues")
        if not isinstance(cues, list) or not cues:
            raise RenderError("srt-package 场景缺少 cues")
        for index, cue in enumerate(cues):
            if cue.get("index") != index + 1:
                raise RenderError(f"cues[{index}] 的 index 必须从 1 连续编号")
            if not (0 <= cue.get("start", 0) < cue.get("end", 0) <= seconds):
                raise RenderError(f"cues[{index}] 的时间超出成片时长")
            text = cue.get("text", "")
            if not isinstance(text, str) or not text:
                raise RenderError(f"cues[{index}] 缺少字幕文本")
            if contains_emoji(text):
                raise RenderError(f"cues[{index}] 的字幕含有表情符号")
            check_shot(cue.get("shot"), False, f"cues[{index}].shot")
