#!/usr/bin/env python3
"""reel-system 统一校验入口。

只依赖 Python 3 标准库。检查 JSON 语法与 JSON Schema（JSON 结构约束）的关键结构、
主题继承、组件参数锁、受控图标、INDEX.md 链接，以及大文件 / Git LFS（Git 大文件存储）、
疑似密钥和本机环境路径。任一失败则退出码为 1。
"""

from __future__ import annotations

import ast
import importlib.util
import json
import os
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent


def _load_kit():
    path = ROOT / "adapters" / "python-pillow" / "core" / "kit.py"
    spec = importlib.util.spec_from_file_location("reel_shared_kit", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("无法加载共享校验工具")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


_KIT = _load_kit()
contains_emoji = _KIT.contains_emoji
deep_merge = _KIT.deep_merge
seen_duplicate = _KIT.seen_duplicate
SIZE_LIMIT = 256 * 1024
TIER_SECONDS = {"short": 3, "standard": 6, "long": 10}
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
SCHEMA_KEYS = {
    "$schema",
    "$id",
    "$defs",
    "$ref",
    "title",
    "description",
    "type",
    "required",
    "properties",
    "additionalProperties",
    "pattern",
    "minLength",
    "maxLength",
    "minimum",
    "maximum",
    "exclusiveMinimum",
    "exclusiveMaximum",
    "minItems",
    "maxItems",
    "items",
    "enum",
    "const",
    "allOf",
    "anyOf",
    "oneOf",
    "if",
    "then",
    "else",
    "examples",
}
TEXT_SUFFIXES = {".md", ".json", ".py", ".svg", ".yml", ".yaml", ".txt", ".js", ".mjs", ".css", ".html"}
TEXT_NAMES = {".gitignore", ".gitattributes", ".env.example", "LICENSE", "NOTICE", "VERSION"}
ALLOWED_BINARY_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}
FORBIDDEN_SUFFIXES = {
    ".mp4",
    ".mov",
    ".webm",
    ".mkv",
    ".avi",
    ".gif",
    ".wav",
    ".mp3",
    ".zip",
    ".psd",
    ".ttf",
    ".otf",
    ".ttc",
    ".woff",
    ".woff2",
    ".pem",
    ".key",
    ".p12",
    ".pfx",
}
FORBIDDEN_NAMES = {
    ".env",
    "credentials.json",
    "secrets.json",
    "id_rsa",
    "id_dsa",
    "id_ed25519",
}
SVG_TAGS = {"svg", "g", "path", "circle", "rect", "line", "polyline", "polygon", "ellipse", "title", "desc"}
IMPORT_ALLOW = {
    "__future__",
    "ast",
    "importlib",
    "json",
    "os",
    "re",
    "sys",
    "pathlib",
    "subprocess",
    "xml",
    "urllib",
}


def rel(path: Path) -> str:
    return path.resolve().relative_to(ROOT).as_posix()


def read_text(path: Path) -> str:
    data = path.read_bytes()
    if data.startswith(b"\xef\xbb\xbf"):
        raise ValueError("不允许 UTF-8 BOM")
    return data.decode("utf-8")


def load_json(path: Path):
    def pairs(items):
        obj = {}
        for key, value in items:
            if key in obj:
                raise ValueError(f"重复键 {key}")
            obj[key] = value
        return obj

    return json.loads(read_text(path), object_pairs_hook=pairs)


def git_files(extra: list[str]) -> list[Path]:
    out = subprocess.check_output(["git", "ls-files", "-z", *extra], cwd=ROOT, stderr=subprocess.DEVNULL)
    files = []
    for raw in out.split(b"\0"):
        if raw:
            files.append(ROOT / raw.decode("utf-8"))
    return files


def json_type(value) -> str:
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, int):
        return "integer"
    if isinstance(value, float):
        return "number"
    if isinstance(value, str):
        return "string"
    if isinstance(value, list):
        return "array"
    if isinstance(value, dict):
        return "object"
    return "unknown"


def type_ok(value, expected) -> bool:
    actual = json_type(value)
    types = expected if isinstance(expected, list) else [expected]
    if actual in types:
        return True
    return actual == "integer" and "number" in types


def resolve_ref(root: dict, ref: str):
    if not isinstance(ref, str) or not ref.startswith("#/"):
        raise KeyError(ref)
    node = root
    for raw in ref[2:].split("/"):
        part = raw.replace("~1", "/").replace("~0", "~")
        if not isinstance(node, dict) or part not in node:
            raise KeyError(ref)
        node = node[part]
    return node


def validate(instance, schema, root, path="$", depth=0) -> list[str]:
    """实现本仓库 Schema 实际用到的 JSON Schema 草案 2020-12 子集。"""
    if depth > 48:
        return [f"{path} Schema 嵌套过深"]
    if not isinstance(schema, dict):
        return [f"{path} 子 Schema 不是对象"]
    errors: list[str] = []
    if "$ref" in schema:
        try:
            target = resolve_ref(root, schema["$ref"])
        except KeyError:
            return [f"{path} 无法解析 {schema.get('$ref')}"]
        errors.extend(validate(instance, target, root, path, depth + 1))
        rest = {key: value for key, value in schema.items() if key != "$ref"}
        if rest:
            errors.extend(validate(instance, rest, root, path, depth + 1))
        return errors

    if "allOf" in schema:
        for index, sub in enumerate(schema["allOf"]):
            errors.extend(validate(instance, sub, root, path, depth + 1))
    if "anyOf" in schema:
        if not any(not validate(instance, sub, root, path, depth + 1) for sub in schema["anyOf"]):
            errors.append(f"{path} 未命中任何 anyOf 分支")
    if "oneOf" in schema:
        matched = sum(not validate(instance, sub, root, path, depth + 1) for sub in schema["oneOf"])
        if matched != 1:
            errors.append(f"{path} oneOf 命中 {matched} 个分支，需要恰好 1 个")
    if "if" in schema:
        matched = not validate(instance, schema["if"], root, path, depth + 1)
        branch = "then" if matched else "else"
        if branch in schema:
            errors.extend(validate(instance, schema[branch], root, path, depth + 1))

    if "type" in schema and not type_ok(instance, schema["type"]):
        errors.append(f"{path} 类型应为 {schema['type']}，实际是 {json_type(instance)}")
        return errors
    if "const" in schema and instance != schema["const"]:
        errors.append(f"{path} 必须等于规定常量")
    if "enum" in schema and instance not in schema["enum"]:
        errors.append(f"{path} 不在枚举 {schema['enum']} 中")
    if isinstance(instance, str):
        if "minLength" in schema and len(instance) < schema["minLength"]:
            errors.append(f"{path} 短于 {schema['minLength']}")
        if "maxLength" in schema and len(instance) > schema["maxLength"]:
            errors.append(f"{path} 长于 {schema['maxLength']}")
        if "pattern" in schema:
            try:
                if re.search(schema["pattern"], instance) is None:
                    errors.append(f"{path} 不符合模式 {schema['pattern']}")
            except re.error as exc:
                errors.append(f"{path} 正则无法编译：{exc}")
    if isinstance(instance, (int, float)) and not isinstance(instance, bool):
        if "minimum" in schema and instance < schema["minimum"]:
            errors.append(f"{path} 小于 {schema['minimum']}")
        if "maximum" in schema and instance > schema["maximum"]:
            errors.append(f"{path} 大于 {schema['maximum']}")
        if "exclusiveMinimum" in schema and instance <= schema["exclusiveMinimum"]:
            errors.append(f"{path} 必须大于 {schema['exclusiveMinimum']}")
        if "exclusiveMaximum" in schema and instance >= schema["exclusiveMaximum"]:
            errors.append(f"{path} 必须小于 {schema['exclusiveMaximum']}")
    if "required" in schema or "properties" in schema or "additionalProperties" in schema:
        if not isinstance(instance, dict):
            errors.append(f"{path} 必须是对象")
        else:
            allowed = set(schema.get("properties", {}))
            if schema.get("additionalProperties") is False:
                extra = sorted(set(instance) - allowed)
                if extra:
                    errors.append(f"{path} 出现未声明字段：{', '.join(extra)}")
            for key in schema.get("required", []):
                if key not in instance:
                    errors.append(f"{path} 缺少 {key}")
            for key, sub in schema.get("properties", {}).items():
                if key in instance:
                    errors.extend(validate(instance[key], sub, root, f"{path}.{key}", depth + 1))
            extra_schema = schema.get("additionalProperties")
            if isinstance(extra_schema, dict):
                for key in sorted(set(instance) - allowed):
                    errors.extend(validate(instance[key], extra_schema, root, f"{path}.{key}", depth + 1))
    if "minItems" in schema or "maxItems" in schema or "items" in schema:
        if not isinstance(instance, list):
            errors.append(f"{path} 必须是数组")
        else:
            if "minItems" in schema and len(instance) < schema["minItems"]:
                errors.append(f"{path} 少于 {schema['minItems']} 项")
            if "maxItems" in schema and len(instance) > schema["maxItems"]:
                errors.append(f"{path} 多于 {schema['maxItems']} 项")
            if "items" in schema:
                for index, item in enumerate(instance):
                    errors.extend(validate(item, schema["items"], root, f"{path}[{index}]", depth + 1))
    return errors


def walk_schema_keywords(node, path, root, notes: list[str]) -> None:
    if isinstance(node, bool) or not isinstance(node, dict):
        notes.append(f"{path} Schema 节点不是对象")
        return
    unknown = sorted(set(node) - SCHEMA_KEYS)
    if unknown:
        notes.append(f"{path} 含有校验器不执行的关键字：{', '.join(unknown)}")
    if "required" in node and isinstance(node.get("properties"), dict) and isinstance(node["required"], list):
        missing = [name for name in node["required"] if name not in node["properties"]]
        if missing:
            notes.append(f"{path} required 引用了不存在的字段：{', '.join(missing)}")
    for key, value in node.items():
        if key in {"properties", "$defs"} and isinstance(value, dict):
            for name, sub in value.items():
                walk_schema_keywords(sub, f"{path}.{key}.{name}", root, notes)
        elif key in {"items", "if", "then", "else"} and isinstance(value, dict):
            walk_schema_keywords(value, f"{path}.{key}", root, notes)
        elif key == "additionalProperties" and isinstance(value, dict):
            walk_schema_keywords(value, f"{path}.additionalProperties", root, notes)
        elif key in {"allOf", "anyOf", "oneOf"} and isinstance(value, list):
            for index, sub in enumerate(value):
                walk_schema_keywords(sub, f"{path}.{key}[{index}]", root, notes)
        elif key == "$ref" and isinstance(value, str):
            if not value.startswith("#/"):
                notes.append(f"{path} 只允许文档内 $ref：{value}")
            else:
                try:
                    resolve_ref(root, value)
                except KeyError:
                    notes.append(f"{path} 断掉的 $ref：{value}")


def path_leak_patterns() -> list[tuple[str, re.Pattern[str]]]:
    """片段拼接。本函数整段不参与扫描，避免定义误伤自己。"""
    folded = [
        ("环境目录", "cur" + "sor"),  # path-leak-definition
        ("用户目录", "Us" + "ers"),  # path-leak-definition
        ("家目录", "ho" + "me"),  # path-leak-definition
    ]
    slash = "/"
    compiled = []
    for label, leaf in folded:
        compiled.append((label, re.compile(re.escape(slash + leaf + slash))))
    return compiled


def lines_for_path_scan(path: Path, text: str) -> list[tuple[int, str]]:
    """跟踪文本逐行扫描。checks/run_all.py 里的路径正则定义整段跳过。"""
    raw = list(enumerate(text.splitlines(), 1))
    if rel(path) != "checks/run_all.py":
        return raw
    skipping = False
    kept = []
    for lineno, line in raw:
        if line.startswith("def path_leak_patterns("):
            skipping = True
            continue
        if skipping:
            if line.startswith("def "):
                skipping = False
            else:
                continue
        kept.append((lineno, line))
    return kept


def secret_patterns() -> list[tuple[str, re.Pattern[str]]]:
    """模式由片段拼出，避免检查脚本的源码误伤自己。"""
    specs = [
        ("私钥块", "-----BEGIN " + "(?:RSA |OPENSSH |EC )?PRIVATE KEY-----"),
        ("云访问密钥", "AK" + "IA[0-9A-Z]{16}"),
        ("托管个人令牌", "gh" + "p_[A-Za-z0-9]{20,}"),
        ("托管细粒度令牌", "github" + r"_pat_[A-Za-z0-9_]{20,}"),
        ("聊天令牌", "xo" + r"x[baprs]-[A-Za-z0-9-]{10,}"),
        (
            "赋值型密钥",
            r"(?i)\b(?:api[_-]?key|secret|password|access[_-]?token)\b\s*[:=]\s*['\"][^'\"]{6,}['\"]",
        ),
    ]
    return [(name, re.compile(pattern)) for name, pattern in specs]


def lfs_globs(text: str) -> list[str]:
    globs = []
    for line in text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        parts = stripped.split()
        if parts and "filter=lfs" in parts:
            globs.append(parts[0])
    return globs


def matches_lfs(path: str, globs: list[str]) -> bool:
    for pattern in globs:
        if pattern.startswith("*.") and path.endswith(pattern[1:]):
            return True
    return False


def index_is_lfs_pointer(path: str) -> bool:
    try:
        blob = subprocess.check_output(["git", "cat-file", "-p", f":{path}"], cwd=ROOT, stderr=subprocess.DEVNULL)
    except subprocess.CalledProcessError:
        return False
    return blob.startswith(b"version https://git-lfs.github.com/spec/v1\n")


def is_text_file(path: Path) -> bool:
    return path.name in TEXT_NAMES or path.suffix.lower() in TEXT_SUFFIXES


def local_name(tag: str) -> str:
    return tag.split("}", 1)[1] if tag.startswith("{") else tag


def slugify(text: str) -> str:
    text = text.strip().lower().replace("`", "")
    chars = []
    for char in text:
        if char.isspace() or char == "-":
            chars.append("-")
        elif char.isalnum():
            chars.append(char)
    slug = "".join(chars)
    while "--" in slug:
        slug = slug.replace("--", "-")
    return slug.strip("-")


def heading_slugs(text: str) -> list[str]:
    slugs = []
    fenced = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        match = re.match(r"#{1,6}\s+(.+?)\s*#*\s*$", stripped)
        if match:
            slugs.append(slugify(match.group(1)))
    return slugs


def check_range(value, spec, path, notes: list[str]) -> None:
    if "minimum" in spec and value < spec["minimum"]:
        notes.append(f"{path} 小于 {spec['minimum']}")
    if "maximum" in spec and value > spec["maximum"]:
        notes.append(f"{path} 大于 {spec['maximum']}")


def check_value(value, spec: dict, icon_ids: set[str], path: str, notes: list[str]) -> None:
    kind = spec["type"]
    if kind == "string":
        if not isinstance(value, str):
            notes.append(f"{path} 必须是字符串")
            return
        if "maxLength" in spec and len(value) > spec["maxLength"]:
            notes.append(f"{path} 超过 {spec['maxLength']} 个字符")
        if "minLength" in spec and len(value) < spec["minLength"]:
            notes.append(f"{path} 少于 {spec['minLength']} 个字符")
        if "enum" in spec and value not in spec["enum"]:
            notes.append(f"{path} 不在 {spec['enum']} 中")
        if contains_emoji(value):
            notes.append(f"{path} 含表情符号，不能放进渲染文字")
    elif kind == "integer":
        if isinstance(value, bool) or not isinstance(value, int):
            notes.append(f"{path} 必须是整数")
            return
        check_range(value, spec, path, notes)
    elif kind == "number":
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            notes.append(f"{path} 必须是数字")
            return
        check_range(value, spec, path, notes)
    elif kind == "boolean":
        if not isinstance(value, bool):
            notes.append(f"{path} 必须是布尔值")
    elif kind == "color-role":
        if value not in COLOR_ROLES:
            notes.append(f"{path} 不是色彩角色")
    elif kind == "icon-id":
        if not isinstance(value, str) or value not in icon_ids:
            notes.append(f"{path} 不是已登记图标")
        elif "enum" in spec and value not in spec["enum"]:
            notes.append(f"{path} 不在组件允许的图标枚举中")
    elif kind == "array":
        if not isinstance(value, list):
            notes.append(f"{path} 必须是数组")
            return
        if "minItems" in spec and len(value) < spec["minItems"]:
            notes.append(f"{path} 少于 {spec['minItems']} 项")
        if "maxItems" in spec and len(value) > spec["maxItems"]:
            notes.append(f"{path} 多于 {spec['maxItems']} 项")
        item_spec = spec.get("items")
        if not isinstance(item_spec, dict):
            notes.append(f"{path} 缺少 items")
            return
        seen = []
        for index, item in enumerate(value):
            item_path = f"{path}[{index}]"
            check_value(item, item_spec, icon_ids, item_path, notes)
            field = spec.get("uniqueField")
            if field and isinstance(item, dict) and seen_duplicate(seen, item.get(field)):
                notes.append(f"{item_path}.{field} 重复")
    elif kind == "object":
        if not isinstance(value, dict):
            notes.append(f"{path} 必须是对象")
            return
        check_params(value, spec.get("fields", []), None, icon_ids, path, notes)
        if "sumFields" in spec and "sumEquals" in spec:
            try:
                total = sum(value[name] for name in spec["sumFields"])
            except KeyError:
                return
            if abs(float(total) - float(spec["sumEquals"])) > 1e-6:
                joined = "+".join(spec["sumFields"])
                notes.append(f"{path} 的 {joined} 必须等于 {spec['sumEquals']}")
    else:
        notes.append(f"{path} 未知参数类型 {kind}")


def check_params(obj, param_list, variants, icon_ids: set[str], path: str, notes: list[str]) -> None:
    if not isinstance(obj, dict):
        notes.append(f"{path} 必须是对象")
        return
    by_name = {}
    for spec in param_list:
        name = spec.get("name")
        if not name:
            notes.append(f"{path} 存在缺少 name 的字段")
            continue
        by_name[name] = spec
    if variants:
        chosen = obj.get("variant")
        active = next((item for item in variants if item["id"] == chosen), None)
        if active is None:
            notes.append(f"{path}.variant 不在变体列表中")
            allowed = set(by_name)
            required = set()
        else:
            allowed = set(active["allows"])
            required = set(active["required"])
    else:
        allowed = set(by_name)
        required = {spec["name"] for spec in param_list if spec.get("required") and spec.get("name")}
    for key in obj:
        if key not in by_name:
            notes.append(f"{path}.{key} 未在 schema 中声明")
        elif key not in allowed:
            notes.append(f"{path}.{key} 不属于当前变体")
    for name in sorted(required):
        if name not in obj:
            notes.append(f"{path}.{name} 缺少必填参数")
    for key, item in obj.items():
        if key in by_name and key in allowed:
            check_value(item, by_name[key], icon_ids, f"{path}.{key}", notes)


def walk_param_spec(spec: dict, path: str, named: bool, icon_ids: set[str], notes: list[str]) -> None:
    if named and ("name" not in spec or "required" not in spec):
        notes.append(f"{path} 具名参数必须同时声明 name 与 required")
    kind = spec.get("type")
    if kind == "string":
        if "enum" not in spec and "maxLength" not in spec:
            notes.append(f"{path} 字符串必须声明 maxLength 或 enum")
    elif kind in {"number", "integer"}:
        if "minimum" not in spec or "maximum" not in spec:
            notes.append(f"{path} 数字必须声明 minimum 与 maximum")
        elif spec["minimum"] > spec["maximum"]:
            notes.append(f"{path} 的最小值大于最大值")
    elif kind == "array":
        if "minItems" not in spec or "maxItems" not in spec or "items" not in spec:
            notes.append(f"{path} 数组必须声明 minItems、maxItems 与 items")
        elif spec["minItems"] > spec["maxItems"]:
            notes.append(f"{path} 的 minItems 大于 maxItems")
        else:
            walk_param_spec(spec["items"], path + ".items", False, icon_ids, notes)
        if "uniqueField" in spec:
            fields = {item.get("name") for item in spec.get("items", {}).get("fields", [])}
            if spec.get("items", {}).get("type") != "object" or spec["uniqueField"] not in fields:
                notes.append(f"{path} 的 uniqueField 必须是对象子字段")
    elif kind == "object":
        fields = spec.get("fields")
        if not fields:
            notes.append(f"{path} 对象必须声明 fields")
        else:
            names = []
            for index, field in enumerate(fields):
                walk_param_spec(field, f"{path}.fields[{index}]", True, icon_ids, notes)
                names.append(field.get("name"))
            if len(names) != len(set(names)):
                notes.append(f"{path} 字段重名")
        if "sumFields" in spec or "sumEquals" in spec:
            if "sumFields" not in spec or "sumEquals" not in spec:
                notes.append(f"{path} 的 sumFields 与 sumEquals 必须成对出现")
            else:
                known = {field.get("name") for field in spec.get("fields", [])}
                missing = sorted(set(spec["sumFields"]) - known)
                if missing:
                    notes.append(f"{path} 的 sumFields 引用了不存在的字段：{', '.join(missing)}")
    elif kind == "icon-id" and "enum" in spec:
        missing = [item for item in spec["enum"] if item not in icon_ids]
        if missing:
            notes.append(f"{path} 的图标枚举未登记：{', '.join(missing)}")
    elif kind == "color-role" and "enum" in spec:
        missing = [item for item in spec["enum"] if item not in COLOR_ROLES]
        if missing:
            notes.append(f"{path} 的色彩枚举无效：{', '.join(map(str, missing))}")
    elif kind not in {"boolean", "color-role", "icon-id"}:
        notes.append(f"{path} 未知参数类型 {kind}")


def collect_strings(value, path: str, found: list[tuple[str, str]]) -> None:
    if isinstance(value, str):
        found.append((path, value))
    elif isinstance(value, list):
        for index, item in enumerate(value):
            collect_strings(item, f"{path}[{index}]", found)
    elif isinstance(value, dict):
        for key, item in value.items():
            collect_strings(item, f"{path}.{key}", found)


def forbidden_terms(packs: dict[str, dict]) -> list[tuple[str, str]]:
    found = []
    for pack_id, pack in packs.items():
        if not pack.get("enabled"):
            continue
        for rule in pack.get("rules", []):
            if rule.get("kind") == "forbidden-substring" and rule.get("severity") == "error":
                for term in rule.get("terms", []):
                    found.append((pack_id, term))
    return found


def scan_terms(strings: list[tuple[str, str]], terms: list[tuple[str, str]], notes: list[str]) -> None:
    for path, text in strings:
        folded = text.casefold()
        if contains_emoji(text):
            notes.append(f"{path} 含表情符号")
        for pack_id, term in terms:
            if term.casefold() in folded:
                notes.append(f"{path} 命中合规规则 {pack_id} 的禁用词")


def check_svg(path: Path, notes: list[str]) -> None:
    try:
        text = read_text(path)
    except (UnicodeError, ValueError) as exc:
        notes.append(f"{rel(path)} 无法按 UTF-8 读取：{exc}")
        return
    lowered = text.lower()
    for snippet in (
        "<script",
        "<foreignobject",
        "<iframe",
        "<embed",
        "<object",
        "<image",
        "<!doctype",
        "<!entity",
        "<![cdata[",
        "javascript:",
        "xlink:href",
    ):
        if snippet in lowered:
            notes.append(f"{rel(path)} 含有禁止片段 {snippet}")
    if re.search(r"\son[a-z]+\s*=", lowered):
        notes.append(f"{rel(path)} 含有事件属性")
    if "style=" in lowered or "url(" in lowered:
        notes.append(f"{rel(path)} 不允许 style 或 url()")
    for match in re.finditer(r"https?://", text, flags=re.I):
        window = text[max(0, match.start() - 40) : match.end() + 24]
        if "www.w3.org/2000/svg" not in window:
            notes.append(f"{rel(path)} 含有外部链接")
            break
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        notes.append(f"{rel(path)} SVG 无法解析：{exc}")
        return
    if local_name(root.tag) != "svg":
        notes.append(f"{rel(path)} 根节点必须是 svg")
        return
    expected = {
        "viewBox": "0 0 24 24",
        "fill": "none",
        "stroke": "currentColor",
        "stroke-width": "2",
        "stroke-linecap": "round",
        "stroke-linejoin": "round",
    }
    for key, value in expected.items():
        actual = root.attrib.get(key)
        if key == "viewBox":
            actual = " ".join((actual or "").split())
        if actual != value:
            notes.append(f"{rel(path)} 根属性 {key} 必须是 {value}")
    for key in ("width", "height"):
        if key in root.attrib and root.attrib[key] != "24":
            notes.append(f"{rel(path)} 的 {key} 若写出则必须是 24")
    for node in root.iter():
        name = local_name(node.tag)
        if name not in SVG_TAGS:
            notes.append(f"{rel(path)} 含有不允许的标签 {name}")
            continue
        if node is not root:
            for key, value in (
                ("fill", "none"),
                ("stroke", "currentColor"),
                ("stroke-width", "2"),
                ("stroke-linecap", "round"),
                ("stroke-linejoin", "round"),
            ):
                if key in node.attrib and node.attrib[key] != value:
                    notes.append(f"{rel(path)} 子节点改写了 {key}")
        if "style" in node.attrib:
            notes.append(f"{rel(path)} 不允许 style 属性")


TYPE_BANDS = {
    "hero": (120, 120, {800}),
    "heroNum": (88, 112, {700, 800}),
    "title": (68, 68, {700}),
    "cardTitle": (56, 56, {700}),
    "section": (48, 48, {600}),
    "subtitle": (46, 46, {600}),
    "label": (44, 44, {600}),
    "body": (42, 42, {500}),
    "caption": (30, 30, {500}),
    "micro": (24, 24, {500}),
}
# 阅读层级。相邻两档必须严格变小，不能相等。
TYPE_LADDER = (
    ("hero", 120),
    ("title", 68),
    ("cardTitle", 56),
    ("section", 48),
    ("body", 42),
    ("caption", 30),
    ("micro", 24),
)
SPACING_LADDER = {"unit": 8, "xs": 8, "sm": 16, "md": 24, "lg": 32, "xl": 48, "2xl": 64}
WEIGHT_NAMES = {"400": "Regular", "500": "Medium", "600": "Semibold", "700": "Bold", "800": "Heavy"}
CJK_FONT_FILES = {
    "400": "MiSans-Regular.ttf",
    "500": "MiSans-Medium.ttf",
    "600": "MiSans-Semibold.ttf",
    "700": "MiSans-Bold.ttf",
    "800": "MiSans-Heavy.ttf",
}


def note_type_scale(typography, label: str, notes: list[str]) -> None:
    if not isinstance(typography, dict):
        notes.append(f"{label} 缺少 typography")
        return
    minimum = typography.get("minSizePx")
    if not isinstance(minimum, int) or minimum < 24:
        notes.append(f"{label} 的 minSizePx 必须大于等于 24")
        minimum = 24
    roles = typography.get("roles")
    if not isinstance(roles, dict):
        notes.append(f"{label} 缺少字号阶梯")
        return
    for name, (low, high, weights) in TYPE_BANDS.items():
        role = roles.get(name)
        if not isinstance(role, dict):
            notes.append(f"{label} 缺少文字层级 {name}")
            continue
        size = role.get("size")
        weight = role.get("weight")
        if not isinstance(size, int) or size < minimum or not low <= size <= high:
            notes.append(f"{label} 的 {name} 字号不在 {low}–{high}，且不得小于 {minimum}")
        if weight not in weights:
            notes.append(f"{label} 的 {name} 字重不在规定档位")
    numeral = roles.get("numeral")
    if not isinstance(numeral, dict) or not isinstance(numeral.get("size"), int) or numeral["size"] < minimum:
        notes.append(f"{label} 的 numeral 小于最小字号")
    elif numeral.get("weight") not in {700, 800}:
        notes.append(f"{label} 的 numeral 必须用 700 或 800")
    elif not (roles.get("heroNum", {}).get("size", 0) > numeral["size"] > roles.get("title", {}).get("size", 0)):
        notes.append(f"{label} 的 numeral 必须落在 heroNum 与 title 之间")
    card_title = roles.get("cardTitle")
    if isinstance(card_title, dict) and abs(float(card_title.get("lineHeight", 0)) - 1.15) > 0.001:
        notes.append(f"{label} 的 cardTitle 行高必须是 1.15")
    note_type_monotonicity(roles, label, notes)


def _expr_has_number(node: ast.AST) -> bool:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        return True
    return any(_expr_has_number(child) for child in ast.iter_child_nodes(node))


def registry_component_ids(source: str) -> list[str] | None:
    """读出 renderers/__init__.py 里 REGISTRY 的组件 id。解析失败时返回 None。"""
    tree = ast.parse(source)
    for node in tree.body:
        targets = node.targets if isinstance(node, ast.Assign) else []
        value = node.value if isinstance(node, ast.Assign) else None
        if not any(isinstance(target, ast.Name) and target.id == "REGISTRY" for target in targets):
            continue
        if not isinstance(value, ast.Dict):
            return None
        keys: list[str] = []
        for key in value.keys:
            if not isinstance(key, ast.Constant) or not isinstance(key.value, str):
                return None
            keys.append(key.value)
        return keys
    return None


def px_numeric_literals(source: str) -> list[tuple[int, str]]:
    """找出 px(<数字字面量>)。名字、spacing 阶梯和其他调用不算。"""
    tree = ast.parse(source)
    hits: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call) or not node.args:
            continue
        func = node.func
        is_px = (isinstance(func, ast.Attribute) and func.attr == "px") or (isinstance(func, ast.Name) and func.id == "px")
        if not is_px or not _expr_has_number(node.args[0]):
            continue
        segment = ast.get_source_segment(source, node) or "px(...)"
        hits.append((node.lineno, segment))
    return hits


def note_type_monotonicity(roles: dict, label: str, notes: list[str]) -> None:
    """hero > title > cardTitle > section > body > caption > micro，且等于规定字号。"""
    previous_name = None
    previous_size = None
    for name, expected in TYPE_LADDER:
        role = roles.get(name)
        size = role.get("size") if isinstance(role, dict) else None
        if not isinstance(size, int):
            notes.append(f"{label} 缺少文字层级 {name}")
            previous_name = None
            previous_size = None
            continue
        if size != expected:
            notes.append(f"{label} 的 {name} 应为 {expected}px，实际是 {size}px")
        if previous_size is not None and size >= previous_size:
            notes.append(f"{label} 的字号倒挂：{previous_name} {previous_size}px 必须大于 {name} {size}px")
        previous_name = name
        previous_size = size


def note_spacing(block, label: str, notes: list[str]) -> None:
    if block.get("spacing") != SPACING_LADDER:
        notes.append(f"{label} 的 spacing 必须是 8px 栅格：xs 8、sm 16、md 24、lg 32、xl 48、2xl 64")


def note_font_weights(fonts, theme_id: str, notes: list[str]) -> None:
    if not isinstance(fonts, dict):
        notes.append(f"{theme_id} 合并后缺少字体字重映射")
        return
    cjk = fonts.get("cjk") if isinstance(fonts.get("cjk"), dict) else {}
    latin = fonts.get("latin") if isinstance(fonts.get("latin"), dict) else {}
    if cjk.get("weightNames") != WEIGHT_NAMES or latin.get("weightNames") != WEIGHT_NAMES:
        notes.append(f"{theme_id} 的字重名称必须是 Regular / Medium / Semibold / Bold / Heavy")
    if cjk.get("files") != CJK_FONT_FILES:
        notes.append(f"{theme_id} 的中文字体必须按字重映射到 MiSans 静态文件")
    if latin.get("variable") != "Geist-VariableFont_wght.ttf":
        notes.append(f"{theme_id} 的拉丁字体必须声明 Geist 可变字体")


def repo_version() -> tuple[str, list[str]]:
    """读取根目录 VERSION。不允许在校验脚本里写死版本号。"""
    path = ROOT / "VERSION"
    if not path.is_file():
        return "", ["缺少 VERSION"]
    try:
        text = read_text(path)
    except (UnicodeError, ValueError) as exc:
        return "", [f"VERSION 无法读取：{exc}"]
    notes: list[str] = []
    if text.count("\n") != 1 or not text.endswith("\n") or text[:-1] != text[:-1].strip() or not text[:-1]:
        notes.append("VERSION 必须是单行版本号，并以换行结束")
    version = text.strip()
    if re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version) is None:
        notes.append("VERSION 必须是主版本.次版本.补丁的 SemVer")
    return version, notes


def function_source(text: str, name: str) -> str:
    marker = f"def {name}("
    start = text.find(marker)
    if start < 0:
        return ""
    nxt = text.find("\ndef ", start + len(marker))
    if nxt < 0:
        return text[start:]
    return text[start:nxt]


def section(title: str, notes: list[str], ok_detail: str) -> tuple[str, str, list[str]]:
    if notes:
        return ("FAIL", title, notes)
    return ("PASS", title, [ok_detail])


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    results = []

    required = [
        "README.md",
        "README.en.md",
        "INDEX.md",
        "VERSION",
        "CHANGELOG.md",
        "ROADMAP.md",
        "CONTRIBUTING.md",
        "specs/PRINCIPLES.md",
        "LICENSE",
        "SECURITY.md",
        "AGENTS.md",
        ".gitignore",
        ".gitattributes",
        ".env.example",
        "specs/DESIGN.md",
        "specs/AGENTS.md",
        "specs/REVIEW_CHECKLIST.md",
        "schemas/README.md",
        "schemas/theme.schema.json",
        "schemas/scene.schema.json",
        "schemas/component.schema.json",
        "schemas/icon-manifest.schema.json",
        "schemas/compliance.schema.json",
        "themes/README.md",
        "themes/editorial-light.json",
        "themes/dark-tech.json",
        "components/README.md",
        "components/motifs/README.md",
        "assets/icons/README.md",
        "assets/icons/manifest.json",
        "compliance/README.md",
        "compliance/none.json",
        "compliance/example-general-cn.json",
        "adapters/README.md",
        "adapters/interface.md",
        "checks/README.md",
        "checks/run_all.py",
        "examples/README.md",
        "golden/README.md",
        "golden/editorial-light-contact-sheet.webp",
        "golden/dark-tech-contact-sheet.webp",
        "adapters/python-pillow/README.md",
        "adapters/python-pillow/requirements.txt",
        "adapters/python-pillow/cli.py",
        "adapters/python-pillow/smoke_test.py",
        "adapters/python-pillow/generate_golden.py",
        "adapters/python-pillow/core/theme.py",
        "adapters/python-pillow/core/canvas.py",
        "adapters/python-pillow/core/compliance.py",
        "adapters/python-pillow/core/video.py",
        "adapters/python-pillow/renderers/curve_compare.py",
        "adapters/python-pillow/renderers/bar_compare.py",
        "adapters/python-pillow/renderers/particle_ratio.py",
        "adapters/python-pillow/renderers/iso_queue.py",
        "adapters/python-pillow/renderers/checklist_cards.py",
        "adapters/python-pillow/renderers/mechanisms.py",
        "adapters/python-pillow/renderers/circadian_arc.py",
        ".github/PULL_REQUEST_TEMPLATE.md",
        ".github/ISSUE_TEMPLATE/config.yml",
        ".github/ISSUE_TEMPLATE/new-theme.md",
        ".github/ISSUE_TEMPLATE/new-component.md",
        ".github/workflows/ci.yml",
    ]
    for name in (
        "curve-compare",
        "bar-compare",
        "particle-ratio",
        "iso-queue",
        "mechanisms",
        "checklist-cards",
    ):
        required.extend(
            [
                f"components/{name}/schema.json",
                f"components/{name}/README.md",
                f"components/{name}/example.json",
            ]
        )
    required.extend(
        [
            "components/motifs/circadian-arc/schema.json",
            "components/motifs/circadian-arc/README.md",
            "components/motifs/circadian-arc/example.json",
        ]
    )
    missing = [item for item in required if not (ROOT / item).is_file()]
    results.append(section("必要文件", [f"缺少 {item}" for item in missing], f"{len(required)} 个入口文件齐全"))

    hygiene: list[str] = []
    try:
        universe = git_files(["-co", "--exclude-standard"])
        tracked_files = git_files([])
        tracked = {rel(path) for path in tracked_files}
    except (subprocess.CalledProcessError, FileNotFoundError) as exc:
        universe = []
        tracked_files = []
        tracked = set()
        hygiene.append(f"无法读取 Git 文件列表：{exc}")
    gitignore = (ROOT / ".gitignore").read_text(encoding="utf-8") if (ROOT / ".gitignore").is_file() else ""
    attributes = (ROOT / ".gitattributes").read_text(encoding="utf-8") if (ROOT / ".gitattributes").is_file() else ""
    for snippet in ("overrides/", ".env", "*.mp4", "*.mov", "*.webm", "__pycache__/"):
        if snippet not in gitignore:
            hygiene.append(f".gitignore 缺少 {snippet}")
    for snippet in (
        "*.mp4 filter=lfs diff=lfs merge=lfs -text",
        "*.mov filter=lfs diff=lfs merge=lfs -text",
        "*.webm filter=lfs diff=lfs merge=lfs -text",
        "*.png filter=lfs diff=lfs merge=lfs -text",
        "*.jpg filter=lfs diff=lfs merge=lfs -text",
        "*.zip filter=lfs diff=lfs merge=lfs -text",
    ):
        if snippet not in attributes:
            hygiene.append(f".gitattributes 缺少 LFS 规则 {snippet}")
    globs = lfs_globs(attributes)
    patterns = secret_patterns()
    for path in universe:
        if not path.exists() or path.is_dir():
            continue
        path_rel = rel(path)
        if path.is_symlink():
            hygiene.append(f"{path_rel} 是符号链接")
            continue
        if path_rel == "overrides" or path_rel.startswith("overrides/"):
            hygiene.append(f"{path_rel} 属于私有覆盖层，不能出现在仓库文件列表中")
        suffix = path.suffix.lower()
        lower_name = path.name.lower()
        if suffix in FORBIDDEN_SUFFIXES or lower_name in FORBIDDEN_NAMES or lower_name.startswith("id_rsa."):
            hygiene.append(f"{path_rel} 属于禁止入库的类型")
        if path_rel.startswith(".env") and path.name != ".env.example":
            hygiene.append(f"{path_rel} 是环境文件，不能入库")
        size = path.stat().st_size
        small_golden = path_rel.startswith("golden/") and suffix in {".webp", ".png", ".jpg", ".jpeg"} and size <= SIZE_LIMIT
        lfs_match = matches_lfs(path_rel, globs)
        if lfs_match and not small_golden:
            if path_rel not in tracked or not index_is_lfs_pointer(path_rel):
                hygiene.append(f"{path_rel} 匹配 Git LFS 规则，但索引中不是 LFS 指针")
        elif size > SIZE_LIMIT:
            hygiene.append(f"{path_rel} 超过 {SIZE_LIMIT // 1024} KiB，且未按 Git LFS 存放")
        if is_text_file(path):
            try:
                text = read_text(path)
            except (UnicodeError, ValueError) as exc:
                hygiene.append(f"{path_rel} 文本读取失败：{exc}")
                continue
            for name, pattern in patterns:
                if pattern.search(text):
                    hygiene.append(f"{path_rel} 命中疑似敏感模式：{name}")
                    break
        elif suffix not in ALLOWED_BINARY_SUFFIXES:
            hygiene.append(f"{path_rel} 不是允许的文本或预览图类型")
    for path in (ROOT / "checks").glob("*.py"):
        text = path.read_text(encoding="utf-8")
        for module in re.findall(r"^(?:import|from)\s+([A-Za-z0-9_]+)", text, flags=re.M):
            if module not in IMPORT_ALLOW:
                hygiene.append(f"{rel(path)} 引入了标准库之外的模块 {module}")
    results.append(section("仓库卫生", hygiene, f"已检查 {len(universe)} 个文件，阈值 {SIZE_LIMIT // 1024} KiB"))

    path_notes: list[str] = []
    leak_patterns = path_leak_patterns()
    scanned_text = 0
    for path in tracked_files:
        if not path.is_file() or path.is_symlink() or not is_text_file(path):
            continue
        try:
            text = read_text(path)
        except (UnicodeError, ValueError) as exc:
            path_notes.append(f"{rel(path)} 文本读取失败：{exc}")
            continue
        scanned_text += 1
        for lineno, line in lines_for_path_scan(path, text):
            for label, pattern in leak_patterns:
                if pattern.search(line):
                    path_notes.append(f"{rel(path)}:{lineno} 含有禁止的本机路径（{label}）")
                    break
    results.append(section("环境路径", path_notes, f"已扫描 {scanned_text} 个已跟踪文本文件"))

    json_notes: list[str] = []
    documents: dict[str, object] = {}
    for path in sorted(ROOT.rglob("*.json")):
        if ".git" in path.parts or "overrides" in path.parts or "__pycache__" in path.parts:
            continue
        try:
            documents[rel(path)] = load_json(path)
        except (UnicodeError, ValueError, json.JSONDecodeError) as exc:
            json_notes.append(f"{rel(path)}：{exc}")
    results.append(section("JSON 语法", json_notes, f"{len(documents)} 个 JSON 文件可解析"))

    schema_notes: list[str] = []
    schema_docs = {}
    for path in sorted((ROOT / "schemas").glob("*.schema.json")):
        key = rel(path)
        doc = documents.get(key)
        if not isinstance(doc, dict):
            schema_notes.append(f"{key} 不是对象")
            continue
        schema_docs[path.name] = doc
        if "2020-12" not in str(doc.get("$schema", "")):
            schema_notes.append(f"{key} 必须声明 draft 2020-12")
        if doc.get("type") != "object" or doc.get("additionalProperties") is not False:
            schema_notes.append(f"{key} 根节点必须是 additionalProperties=false 的对象")
        walk_schema_keywords(doc, key, doc, schema_notes)
    color_props = set(schema_docs.get("theme.schema.json", {}).get("$defs", {}).get("colors", {}).get("properties", {}))
    if color_props != set(COLOR_ROLES):
        schema_notes.append("theme.schema.json 的色彩角色与校验器常量不一致")
    results.append(section("Schema 关键字", schema_notes, f"{len(schema_docs)} 份 Schema 只使用已实现的关键字"))

    def bind(path_rel: str, schema_name: str, notes: list[str]) -> dict | None:
        data = documents.get(path_rel)
        schema = schema_docs.get(schema_name)
        if not isinstance(data, dict) or schema is None:
            notes.append(f"{path_rel} 无法按 {schema_name} 校验")
            return None
        schema_path = ROOT / "schemas" / schema_name
        expected_ref = Path(os.path.relpath(schema_path, (ROOT / path_rel).parent)).as_posix()
        if data.get("$schema") != expected_ref:
            notes.append(f"{path_rel} 的 $schema 应为 {expected_ref}")
        notes.extend(validate(data, schema, schema, path_rel))
        return data

    icon_notes: list[str] = []
    manifest = bind("assets/icons/manifest.json", "icon-manifest.schema.json", icon_notes)
    icon_ids: set[str] = set()
    if isinstance(manifest, dict):
        seen = set()
        for icon in manifest.get("icons", []):
            icon_id = icon.get("id")
            if icon_id in seen:
                icon_notes.append(f"图标 id 重复：{icon_id}")
            seen.add(icon_id)
            if icon.get("file") != f"svg/{icon_id}.svg":
                icon_notes.append(f"{icon_id} 的文件路径必须是 svg/{icon_id}.svg")
            svg_path = ROOT / "assets" / "icons" / icon.get("file", "")
            if not svg_path.is_file():
                icon_notes.append(f"缺少图标文件 {icon.get('file')}")
            else:
                check_svg(svg_path, icon_notes)
        icon_ids = {icon_id for icon_id in seen if isinstance(icon_id, str)}
        if len(icon_ids) < 24:
            icon_notes.append(f"图标少于 24 个，当前 {len(icon_ids)}")
        on_disk = {path.name for path in (ROOT / "assets" / "icons" / "svg").glob("*.svg")} if (ROOT / "assets/icons/svg").is_dir() else set()
        listed = {f"{icon_id}.svg" for icon_id in icon_ids}
        for name in sorted(on_disk - listed):
            icon_notes.append(f"assets/icons/svg/{name} 未写入 manifest.json")
        for name in sorted(listed - on_disk):
            icon_notes.append(f"manifest.json 登记了不存在的 {name}")
    results.append(section("受控图标", icon_notes, f"{len(icon_ids)} 个图标通过线条与安全检查"))

    golden_notes: list[str] = []
    for name in (
        "golden/README.md",
        "golden/editorial-light-contact-sheet.webp",
        "golden/dark-tech-contact-sheet.webp",
        "golden/vox-sand-light-contact-sheet.webp",
    ):
        file = ROOT / name
        if not file.is_file():
            golden_notes.append(f"缺少 {name}")
            continue
        if name.endswith(".webp"):
            blob = file.read_bytes()[:16]
            if not (len(blob) >= 12 and blob[:4] == b"RIFF" and blob[8:12] == b"WEBP"):
                golden_notes.append(f"{name} 不是 WebP 图像")
            if blob.startswith(b"version https://git-lfs"):
                golden_notes.append(f"{name} 不能是 Git LFS 指针")
            if file.stat().st_size > SIZE_LIMIT:
                golden_notes.append(f"{name} 超过 {SIZE_LIMIT // 1024} KiB")
    results.append(section("标准样片", golden_notes, "三张主题拼版均小于 256 KiB"))

    adapter_notes: list[str] = []
    adapter_root = ROOT / "adapters" / "python-pillow"
    if not adapter_root.is_dir():
        adapter_notes.append("缺少 adapters/python-pillow")
    else:
        for name in ("cli.py", "smoke_test.py", "generate_golden.py", "requirements.txt", "README.md"):
            if not (adapter_root / name).is_file():
                adapter_notes.append(f"缺少 adapters/python-pillow/{name}")
        for name in ("theme.py", "canvas.py", "compliance.py", "video.py"):
            if not (adapter_root / "core" / name).is_file():
                adapter_notes.append(f"缺少 adapters/python-pillow/core/{name}")
        for name in (
            "curve_compare.py",
            "bar_compare.py",
            "particle_ratio.py",
            "iso_queue.py",
            "checklist_cards.py",
            "mechanisms.py",
            "circadian_arc.py",
        ):
            if not (adapter_root / "renderers" / name).is_file():
                adapter_notes.append(f"缺少渲染器 {name}")
    results.append(section("参考适配器", adapter_notes, "python-pillow 的核心路径齐全"))

    grid_notes: list[str] = []
    renderer_dir = ROOT / "adapters" / "python-pillow" / "renderers"
    renderer_files = sorted(renderer_dir.glob("*.py")) if renderer_dir.is_dir() else []
    if not renderer_files:
        grid_notes.append("缺少 adapters/python-pillow/renderers")
    for path in renderer_files:
        try:
            hits = px_numeric_literals(read_text(path))
        except (SyntaxError, UnicodeError, ValueError) as exc:
            grid_notes.append(f"{rel(path)} 无法按语法树检查：{exc}")
            continue
        for lineno, segment in hits:
            grid_notes.append(f"{rel(path)}:{lineno} 的 px() 使用了数字字面量：{segment}")
    results.append(section("栅格字面量", grid_notes, f"{len(renderer_files)} 个渲染器没有 px() 数字字面量"))

    theme_notes: list[str] = []
    themes: dict[str, dict] = {}
    theme_paths: dict[str, str] = {}
    for path_rel, data in documents.items():
        if not (path_rel.startswith("themes/") or path_rel.startswith("examples/themes/")) or not path_rel.endswith(".json"):
            continue
        bound = bind(path_rel, "theme.schema.json", theme_notes)
        if not isinstance(bound, dict):
            continue
        theme_id = bound.get("id")
        if path_rel.endswith(".sample.json"):
            stem = Path(path_rel).name[: -len(".sample.json")]
        else:
            stem = Path(path_rel).stem
        if theme_id != stem:
            theme_notes.append(f"{path_rel} 的 id 必须与文件名主干 {stem} 一致")
        if theme_id in themes:
            theme_notes.append(f"主题 id 重复：{theme_id}")
        themes[theme_id] = bound
        theme_paths[theme_id] = path_rel

    def resolve_theme(theme_id: str, stack: tuple[str, ...] = ()) -> dict:
        if theme_id in stack:
            raise ValueError("循环继承：" + " -> ".join(stack + (theme_id,)))
        if theme_id not in themes:
            raise KeyError(theme_id)
        current = themes[theme_id]
        parent = current.get("extends")
        if parent is None:
            return current
        if not isinstance(parent, str):
            raise TypeError(theme_id)
        return deep_merge(resolve_theme(parent, stack + (theme_id,)), current)

    public_ids = {theme_id for theme_id, path_rel in theme_paths.items() if path_rel.startswith("themes/")}
    for theme_id, path_rel in theme_paths.items():
        parent = themes[theme_id].get("extends")
        if path_rel.startswith("themes/") and parent is not None and parent not in public_ids:
            theme_notes.append(f"{theme_id} 只能继承 themes/ 中的主题")
        try:
            resolved = resolve_theme(theme_id)
        except (KeyError, TypeError, ValueError) as exc:
            theme_notes.append(f"{theme_id} 继承失败：{exc}")
            continue
        colors = resolved.get("colors", {})
        missing_colors = [name for name in COLOR_ROLES if name not in colors]
        if missing_colors:
            theme_notes.append(f"{theme_id} 合并后缺少色彩角色：{', '.join(missing_colors)}")
        motion = resolved.get("motion", {})
        tiers = motion.get("tiers", {}) if isinstance(motion, dict) else {}
        if tiers != TIER_SECONDS:
            theme_notes.append(f"{theme_id} 合并后的时长档位被改动")
        if path_rel.startswith("themes/"):
            note_type_scale(themes[theme_id].get("typography"), f"{theme_id} 文件", theme_notes)
            note_spacing(themes[theme_id], f"{theme_id} 文件", theme_notes)
            note_font_weights(resolved.get("fonts"), theme_id, theme_notes)
        else:
            note_type_scale(resolved.get("typography"), f"{theme_id} 合并后", theme_notes)
        note_spacing(resolved, f"{theme_id} 合并后", theme_notes)
    if "editorial-light" not in public_ids or "dark-tech" not in public_ids:
        theme_notes.append("缺少 editorial-light 或 dark-tech")
    if themes.get("dark-tech", {}).get("extends") != "editorial-light":
        theme_notes.append("dark-tech 必须 extends editorial-light，以演示继承")
    if themes.get("editorial-light", {}).get("extends") is not None:
        theme_notes.append("editorial-light 必须是完整根主题，extends 为 null")
    results.append(section("主题", theme_notes, f"{len(public_ids)} 个公开主题，{len(themes) - len(public_ids)} 个覆盖示例"))

    isolation_notes: list[str] = []
    example_dir = ROOT / "examples" / "themes"
    example_paths = sorted(example_dir.glob("*.json")) if example_dir.is_dir() else []
    if not example_paths:
        isolation_notes.append("examples/themes 缺少教学主题，无法证明它与生产目录隔离")
    example_ids: set[str] = set()
    for path in example_paths:
        path_rel = rel(path)
        data = documents.get(path_rel)
        if not isinstance(data, dict):
            isolation_notes.append(f"{path_rel} 不是主题对象")
            continue
        example_id = data.get("id")
        if not isinstance(example_id, str):
            isolation_notes.append(f"{path_rel} 缺少 id")
            continue
        example_ids.add(example_id)
        if (ROOT / "themes" / f"{example_id}.json").is_file():
            isolation_notes.append(f"示例主题 {example_id} 泄漏到 themes/{example_id}.json")
        if data.get("extends") not in public_ids:
            isolation_notes.append(f"{path_rel} 必须继承 themes/ 里的生产主题")
    for theme_id in sorted(example_ids & public_ids):
        isolation_notes.append(f"示例主题 {theme_id} 与生产主题 id 重复")
    for path in sorted((ROOT / "themes").glob("*.sample.json")):
        isolation_notes.append(f"{rel(path)} 是示例文件，不能放进生产主题目录")
    catalog_path = ROOT / "adapters" / "python-pillow" / "core" / "theme.py"
    catalog_source = function_source(catalog_path.read_text(encoding="utf-8"), "load_catalog") if catalog_path.is_file() else ""
    if not catalog_source:
        isolation_notes.append("找不到 load_catalog，无法确认生产主题目录")
    elif "examples" in catalog_source:
        isolation_notes.append("load_catalog 仍引用 examples，示例主题会混入生产目录")
    elif 'root / "themes"' not in catalog_source:
        isolation_notes.append("load_catalog 必须读取 themes/ 生产目录")
    results.append(
        section(
            "示例主题隔离",
            isolation_notes,
            f"{len(public_ids)} 个生产主题与 {len(example_ids)} 个示例主题没有混目录",
        )
    )

    component_notes: list[str] = []
    components: dict[str, dict] = {}
    for path in sorted((ROOT / "components").rglob("schema.json")):
        path_rel = rel(path)
        data = bind(path_rel, "component.schema.json", component_notes)
        if not isinstance(data, dict):
            continue
        component_id = data.get("id")
        if component_id != path.parent.name:
            component_notes.append(f"{path_rel} 的 id 必须等于目录名 {path.parent.name}")
        under_motif = "motifs" in path.parts
        if under_motif and data.get("kind") != "motif":
            component_notes.append(f"{path_rel} 位于 motifs/，kind 必须是 motif")
        if not under_motif and data.get("kind") != "component":
            component_notes.append(f"{path_rel} 的 kind 必须是 component")
        if component_id in components:
            component_notes.append(f"组件 id 重复：{component_id}")
        components[component_id] = data
        names = []
        for index, spec in enumerate(data.get("params", [])):
            walk_param_spec(spec, f"{path_rel} params[{index}]", True, icon_ids, component_notes)
            names.append(spec.get("name"))
        if len(names) != len(set(names)):
            component_notes.append(f"{path_rel} 参数重名")
        if len(data.get("aspects", [])) != len(set(data.get("aspects", []))):
            component_notes.append(f"{path_rel} 画幅重复")
        if len(data.get("durationTiers", [])) != len(set(data.get("durationTiers", []))):
            component_notes.append(f"{path_rel} 时长档重复")
        variants = data.get("variants")
        if variants:
            variant_param = next((spec for spec in data["params"] if spec.get("name") == "variant"), None)
            enum = set(variant_param.get("enum", [])) if variant_param else set()
            variant_ids = [item["id"] for item in variants]
            if variant_param is None:
                component_notes.append(f"{path_rel} 有变体时必须声明 variant 参数")
            elif enum != set(variant_ids) or len(variant_ids) != len(set(variant_ids)):
                component_notes.append(f"{path_rel} 的 variant.enum 必须与变体 id 完全一致")
            for item in variants:
                allows = set(item["allows"])
                required_names = set(item["required"])
                if not required_names <= allows:
                    component_notes.append(f"{path_rel} 变体 {item['id']} 的 required 超出 allows")
                unknown = sorted((allows | required_names) - set(names))
                if unknown:
                    component_notes.append(f"{path_rel} 变体 {item['id']} 引用了未知参数：{', '.join(unknown)}")
                if "variant" not in required_names:
                    component_notes.append(f"{path_rel} 变体 {item['id']} 必须要求 variant")
        elif "variant" in names:
            component_notes.append(f"{path_rel} 没有变体列表时不要声明 variant")
        density = data.get("density", {})
        series = next((spec for spec in data.get("params", []) if spec.get("name") == "series"), None)
        if series and "maxSeries" in density and series.get("maxItems", 0) > density["maxSeries"]:
            component_notes.append(f"{path_rel} 的 series 上限超过 maxSeries")
        steps = next((spec for spec in data.get("params", []) if spec.get("name") == "steps"), None)
        if steps and "maxCards" in density and steps.get("maxItems", 0) > density["maxCards"]:
            component_notes.append(f"{path_rel} 的 steps 上限超过 maxCards")
        example_rel = rel(path.parent / "example.json")
        example = documents.get(example_rel)
        if not isinstance(example, dict) or set(example) != {"cases"} or not isinstance(example.get("cases"), list):
            component_notes.append(f"{example_rel} 必须只包含 cases 数组")
            continue
        case_ids = []
        for index, case in enumerate(example["cases"]):
            if not isinstance(case, dict) or set(case) != {"id", "params"}:
                component_notes.append(f"{example_rel} cases[{index}] 只能有 id 与 params")
                continue
            case_ids.append(case.get("id"))
            check_params(
                case.get("params"),
                data.get("params", []),
                data.get("variants"),
                icon_ids,
                f"{example_rel} cases[{index}].params",
                component_notes,
            )
            if data.get("variants") and isinstance(case.get("params"), dict) and case["params"].get("variant") != case.get("id"):
                component_notes.append(f"{example_rel} cases[{index}] 的 id 必须等于 params.variant")
        if data.get("variants"):
            if set(case_ids) != {item["id"] for item in data["variants"]}:
                component_notes.append(f"{example_rel} 必须覆盖每一个变体")
        elif case_ids != ["default"]:
            component_notes.append(f"{example_rel} 无变体组件只能有一个 id 为 default 的用例")
    required_components = {
        "curve-compare",
        "bar-compare",
        "particle-ratio",
        "iso-queue",
        "mechanisms",
        "checklist-cards",
        "circadian-arc",
    }
    missing_components = sorted(required_components - set(components))
    if missing_components:
        component_notes.append("缺少组件：" + ", ".join(missing_components))
    if components.get("circadian-arc", {}).get("kind") != "motif":
        component_notes.append("circadian-arc 必须是母题")
    results.append(section("组件与母题", component_notes, f"{len(components)} 个组件定义通过参数锁"))

    registry_notes: list[str] = []
    registry_path = ROOT / "adapters" / "python-pillow" / "renderers" / "__init__.py"
    component_dirs = {path.parent.name for path in (ROOT / "components").rglob("schema.json")}
    schema_ids = set(components)
    registered: list[str] | None = None
    if not registry_path.is_file():
        registry_notes.append("缺少 renderers/__init__.py，无法核对 REGISTRY")
    else:
        try:
            registered = registry_component_ids(read_text(registry_path))
        except (SyntaxError, UnicodeError, ValueError) as exc:
            registry_notes.append(f"{rel(registry_path)} 无法解析：{exc}")
        if registered is None:
            registry_notes.append(f"{rel(registry_path)} 的 REGISTRY 必须是字符串键的字典")
        else:
            if len(registered) != len(set(registered)):
                registry_notes.append("REGISTRY 有重复的组件 id")
            registered_ids = set(registered)
            missing = sorted(component_dirs - registered_ids)
            extra = sorted(registered_ids - component_dirs)
            if missing:
                registry_notes.append("REGISTRY 缺少组件目录：" + ", ".join(missing))
            if extra:
                registry_notes.append("REGISTRY 多出未建目录的组件：" + ", ".join(extra))
            schema_gap = sorted(schema_ids.symmetric_difference(registered_ids))
            if schema_gap:
                registry_notes.append("REGISTRY 与组件 Schema 的 id 不一致：" + ", ".join(schema_gap))
    results.append(
        section(
            "组件登记",
            registry_notes,
            f"REGISTRY 与 {len(component_dirs)} 个组件目录、Schema 一一对应",
        )
    )

    compliance_notes: list[str] = []
    packs: dict[str, dict] = {}
    for path_rel in sorted(documents):
        if path_rel.startswith("compliance/") and path_rel.endswith(".json"):
            data = bind(path_rel, "compliance.schema.json", compliance_notes)
            if not isinstance(data, dict):
                continue
            if data.get("id") != Path(path_rel).stem:
                compliance_notes.append(f"{path_rel} 的 id 必须与文件名一致")
            if data["id"] in packs:
                compliance_notes.append(f"合规包 id 重复：{data['id']}")
            packs[data["id"]] = data
            rule_ids = [rule.get("id") for rule in data.get("rules", [])]
            if len(rule_ids) != len(set(rule_ids)):
                compliance_notes.append(f"{path_rel} 规则 id 重复")
            for rule in data.get("rules", []):
                kind = rule.get("kind")
                if kind in {"forbidden-substring", "required-substring"} and "terms" not in rule:
                    compliance_notes.append(f"{path_rel} 规则 {rule.get('id')} 缺少 terms")
                if kind == "max-length" and "maxLength" not in rule:
                    compliance_notes.append(f"{path_rel} 规则 {rule.get('id')} 缺少 maxLength")
                if kind == "max-length" and "terms" in rule:
                    compliance_notes.append(f"{path_rel} 规则 {rule.get('id')} 不应同时携带 terms")
                if kind in {"forbidden-substring", "required-substring"} and "maxLength" in rule:
                    compliance_notes.append(f"{path_rel} 规则 {rule.get('id')} 不应携带 maxLength")
            if data.get("id") == "none" and data.get("rules"):
                compliance_notes.append("none.json 必须保持空规则")
    if "none" not in packs or "example-general-cn" not in packs:
        compliance_notes.append("必须同时提供 none 与 example-general-cn")
    terms = forbidden_terms(packs)
    rendered: list[tuple[str, str]] = []
    for path_rel, data in documents.items():
        if path_rel.endswith("/example.json") and path_rel.startswith("components/"):
            collect_strings(data.get("cases") if isinstance(data, dict) else None, path_rel, rendered)
    scan_terms(rendered, terms, compliance_notes)
    results.append(section("合规规则", compliance_notes, f"{len(packs)} 个规则包，示例禁用词 {len(terms)} 条"))

    scene_notes: list[str] = []
    scene_count = 0
    for path_rel in sorted(documents):
        if not path_rel.startswith("examples/scenes/") or not path_rel.endswith(".json"):
            continue
        scene_count += 1
        data = bind(path_rel, "scene.schema.json", scene_notes)
        if not isinstance(data, dict):
            continue
        if data.get("theme") not in public_ids:
            scene_notes.append(f"{path_rel} 的 theme 必须是 themes/ 中的公开主题")
        duration = data.get("duration", {})
        if duration.get("seconds") != TIER_SECONDS.get(duration.get("tier")):
            scene_notes.append(f"{path_rel} 的秒数必须等于档位：short=3、standard=6、long=10")
        try:
            resolved = resolve_theme(data["theme"]) if data.get("theme") in themes else None
        except (KeyError, TypeError, ValueError):
            resolved = None
        if resolved and "safeArea" in data:
            expected_safe = resolved.get("aspects", {}).get(data.get("aspect"), {}).get("safe")
            if data["safeArea"] != expected_safe:
                scene_notes.append(f"{path_rel} 的 safeArea 与主题画幅不一致")
        for pack_id in data.get("compliance", []):
            if pack_id not in packs:
                scene_notes.append(f"{path_rel} 引用了不存在的合规包 {pack_id}")
        strings: list[tuple[str, str]] = []
        if data.get("mode") == "broll":
            for index, shot in enumerate(data.get("shots", [])):
                check_shot(shot, components, icon_ids, f"{path_rel} shots[{index}]", scene_notes, strings, require_time=True)
                if "start" in shot and "end" in shot and duration.get("seconds") is not None:
                    if not (0 <= shot["start"] < shot["end"] <= duration["seconds"]):
                        scene_notes.append(f"{path_rel} shots[{index}] 的时间超出成片时长")
        if data.get("mode") == "srt-package":
            for index, cue in enumerate(data.get("cues", [])):
                if cue.get("index") != index + 1:
                    scene_notes.append(f"{path_rel} cues[{index}] 的 index 必须从 1 连续编号")
                if duration.get("seconds") is not None and not (0 <= cue.get("start", 0) < cue.get("end", 0) <= duration["seconds"]):
                    scene_notes.append(f"{path_rel} cues[{index}] 的时间超出成片时长")
                strings.append((f"{path_rel} cues[{index}].text", cue.get("text", "")))
                shot = cue.get("shot", {})
                if "start" in shot or "end" in shot:
                    scene_notes.append(f"{path_rel} cues[{index}].shot 不要重复写时间")
                check_shot(shot, components, icon_ids, f"{path_rel} cues[{index}].shot", scene_notes, strings, require_time=False)
        active_terms = [(pack_id, term) for pack_id, term in terms if pack_id in data.get("compliance", [])]
        scan_terms(strings, active_terms, scene_notes)
    if scene_count < 2:
        scene_notes.append("至少需要独立 B-roll 与 SRT 包装各一个场景示例")
    results.append(section("场景示例", scene_notes, f"{scene_count} 个场景示例通过协议校验"))

    link_notes: list[str] = []
    link_count = 0
    md_files = [path for path in universe if path.suffix == ".md" and path.exists()]
    for path in md_files:
        try:
            text = read_text(path)
        except (UnicodeError, ValueError) as exc:
            link_notes.append(f"{rel(path)} 无法读取：{exc}")
            continue
        slugs = heading_slugs(text)
        if len(slugs) != len(set(slugs)):
            link_notes.append(f"{rel(path)} 存在重复标题锚点")
        fenced = False
        for line in text.splitlines():
            stripped = line.strip()
            if stripped.startswith("```"):
                fenced = not fenced
                continue
            if fenced:
                continue
            for match in re.finditer(r"!?\[[^\]\n]*\]\(([^)\s]+)\)", line):
                target = unquote(match.group(1).strip())
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                link_count += 1
                anchor = None
                if "#" in target:
                    target, anchor = target.split("#", 1)
                if target in {"", "#"}:
                    destination = path
                else:
                    destination = (path.parent / target).resolve()
                try:
                    destination.relative_to(ROOT)
                except ValueError:
                    link_notes.append(f"{rel(path)} 的链接跳出仓库：{match.group(1)}")
                    continue
                if not destination.exists():
                    link_notes.append(f"{rel(path)} 断链：{match.group(1)}")
                    continue
                if anchor is not None:
                    try:
                        dest_text = read_text(destination) if destination.suffix == ".md" else ""
                    except (UnicodeError, ValueError):
                        dest_text = ""
                    if destination.suffix != ".md" or anchor not in heading_slugs(dest_text):
                        link_notes.append(f"{rel(path)} 的锚点不存在：{match.group(1)}")
    index_path = ROOT / "INDEX.md"
    if index_path.is_file():
        index_text = index_path.read_text(encoding="utf-8")
        for name in sorted(required_components | public_ids | set(packs) | set(schema_docs)):
            if name not in index_text:
                link_notes.append(f"INDEX.md 未提到 {name}")
    results.append(section("索引链接", link_notes, f"{link_count} 条内部链接可解析"))

    doc_notes: list[str] = []
    chinese_docs = [
        "README.md",
        "INDEX.md",
        "CHANGELOG.md",
        "ROADMAP.md",
        "CONTRIBUTING.md",
        "SECURITY.md",
        "specs/PRINCIPLES.md",
        "AGENTS.md",
        "specs/DESIGN.md",
        "specs/AGENTS.md",
        "specs/REVIEW_CHECKLIST.md",
        "checks/README.md",
        "golden/README.md",
        "adapters/python-pillow/README.md",
        "adapters/html-svg-chrome/README.md",
    ]
    for path_rel in chinese_docs:
        file = ROOT / path_rel
        if not file.is_file():
            continue
        text = file.read_text(encoding="utf-8")
        if not any("\u4e00" <= char <= "\u9fff" for char in text):
            doc_notes.append(f"{path_rel} 缺少简体中文正文")
    readme = (ROOT / "README.md").read_text(encoding="utf-8") if (ROOT / "README.md").is_file() else ""
    english = (ROOT / "README.en.md").read_text(encoding="utf-8") if (ROOT / "README.en.md").is_file() else ""
    if "README.en.md" not in "\n".join(readme.splitlines()[:12]):
        doc_notes.append("README.md 顶部需要链到 README.en.md")
    if "README.md" not in "\n".join(english.splitlines()[:12]):
        doc_notes.append("README.en.md 顶部需要链回 README.md")
    version, version_notes = repo_version()
    doc_notes.extend(version_notes)
    changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8") if (ROOT / "CHANGELOG.md").is_file() else ""
    if version and f"## [{version}]" not in changelog:
        doc_notes.append(f"CHANGELOG.md 缺少与 VERSION {version} 对应的条目")
    current_version_markers = (
        ("README.md", readme, re.compile(r"当前(?:版本)?是 `v([0-9]+\.[0-9]+\.[0-9]+)`"), "当前版本是 `vX.Y.Z`"),
        ("README.en.md", english, re.compile(r"[Cc]urrent(?:ly)? (?:version is |is )?v([0-9]+\.[0-9]+\.[0-9]+)"), "currently vX.Y.Z"),
    )
    if version:
        for name, text, pattern, example in current_version_markers:
            found = pattern.findall(text)
            if not found:
                doc_notes.append(f"{name} 需要写明当前版本，例如 {example}")
            for shown in sorted(set(found)):
                if shown != version:
                    doc_notes.append(f"{name} 写的当前版本是 v{shown}，与 VERSION {version} 不一致")
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8") if (ROOT / "LICENSE").is_file() else ""
    if "GNU AFFERO GENERAL PUBLIC LICENSE" not in license_text or "Version 3, 19 November 2007" not in license_text:
        doc_notes.append("LICENSE 不是可识别的 AGPL-3.0 文本")
    notice_text = (ROOT / "NOTICE").read_text(encoding="utf-8") if (ROOT / "NOTICE").is_file() else ""
    if "Copyright (c) 2026 Eric Chu" not in notice_text:
        doc_notes.append("NOTICE 缺少版权署名或文件不存在")
    workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8") if (ROOT / ".github/workflows/ci.yml").is_file() else ""
    if "ubuntu-latest" not in workflow or "python3 checks/run_all.py" not in workflow:
        doc_notes.append("CI 必须在 ubuntu-latest 上运行 python3 checks/run_all.py")
    for banned in ("macos-latest", "windows-latest", "self-hosted"):
        if banned in workflow:
            doc_notes.append(f"CI 不得使用 {banned}")
    for line in workflow.splitlines():
        if "uses:" in line and "actions/checkout@" not in line:
            doc_notes.append(f"CI 只允许官方 checkout 动作：{line.strip()}")
    results.append(section("文档与工作流", doc_notes, "中英文入口、更新日志与免费 CI 约束有效"))

    print("reel-system 校验")
    print()
    failed = False
    for status, title, notes in results:
        if status == "PASS":
            detail = notes[0] if notes else ""
            print(f"[PASS] {title}" + (f"：{detail}" if detail else ""))
        else:
            failed = True
            print(f"[FAIL] {title}")
            for note in notes[:40]:
                print(f"  - {note}")
            if len(notes) > 40:
                print(f"  - 另有 {len(notes) - 40} 条")
    print()
    if failed:
        print("未通过。")
        return 1
    print("全部通过。")
    return 0


def check_shot(shot, components, icon_ids, path, notes, strings, require_time: bool) -> None:
    if not isinstance(shot, dict):
        notes.append(f"{path} 不是对象")
        return
    if require_time and ("start" not in shot or "end" not in shot):
        notes.append(f"{path} 缺少 start 或 end")
    component = components.get(shot.get("component"))
    if component is None:
        notes.append(f"{path} 引用了未知组件 {shot.get('component')}")
        return
    params = shot.get("params")
    check_params(params, component.get("params", []), component.get("variants"), icon_ids, path + ".params", notes)
    collect_strings(params, path + ".params", strings)


if __name__ == "__main__":
    sys.exit(main())
