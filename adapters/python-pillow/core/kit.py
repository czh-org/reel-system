"""校验和主题合并共用的纯函数。

只依赖标准库，这样 checks/run_all.py 和参考适配器可以引用同一份实现。
"""

from __future__ import annotations


def contains_emoji(text: str) -> bool:
    for char in text:
        code = ord(char)
        if code >= 0x1F000 or 0x2600 <= code <= 0x27BF or code in (0xFE0E, 0xFE0F, 0x200D):
            return True
    return False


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


def seen_duplicate(seen: list, marker) -> bool:
    """把 marker 记入 seen。已经出现过时返回 True。"""
    if marker in seen:
        return True
    seen.append(marker)
    return False
