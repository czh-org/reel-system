"""加载合规包，在渲染前预扫配置，并在绘制文字时审计画面文案。"""

from __future__ import annotations

from pathlib import Path

from .canvas import contains_emoji
from .errors import RenderError
from .io import load_json, repo_root, repo_version


def load_packs(pack_ids: list[str], root: Path | None = None) -> list[dict]:
    root = root or repo_root()
    packs = []
    for pack_id in pack_ids:
        override = root / "overrides" / "compliance" / f"{pack_id}.json"
        public = root / "compliance" / f"{pack_id}.json"
        path = override if override.is_file() else public
        if not path.is_file():
            raise RenderError(f"未知的合规包 {pack_id}")
        data = load_json(path)
        if data.get("id") != pack_id:
            raise RenderError(f"{path.name} 的 id 与文件名不一致")
        packs.append(data)
    return packs


class Auditor:
    def __init__(self, packs: list[dict]):
        self.packs = packs
        self.findings: list[dict] = []
        self._seen: set[tuple] = set()
        self._corpus: dict[str, list[str]] = {}
        self._required: list[tuple] = []

    def prescan_scene(self, scene: dict) -> None:
        if scene.get("mode") == "broll":
            for shot in scene.get("shots", []):
                self._walk(str(shot.get("id")), shot.get("params"))
        elif scene.get("mode") == "srt-package":
            for cue in scene.get("cues", []):
                shot = cue.get("shot") or {}
                shot_id = str(shot.get("id") or cue.get("index"))
                self.observe(shot_id, str(cue.get("text") or ""))
                self._walk(shot_id, shot.get("params"))

    def _walk(self, shot_id: str, value, key: str = "") -> None:
        if isinstance(value, str):
            self.observe(shot_id, value, role="title" if key == "title" else None)
        elif isinstance(value, dict):
            for name, item in value.items():
                self._walk(shot_id, item, name)
        elif isinstance(value, list):
            for item in value:
                self._walk(shot_id, item, key)

    def observe(self, shot_id: str, text: str, role: str | None = None) -> None:
        if not text:
            return
        if contains_emoji(text):
            raise RenderError(f"镜头 {shot_id} 的文字含有表情符号，不能画到画面上")
        self._corpus.setdefault(str(shot_id), []).append(text)
        for pack in self.packs:
            if not self._executed(pack):
                continue
            for rule in pack.get("rules", []):
                kind = rule.get("kind")
                if kind == "forbidden-substring":
                    folded = text.casefold()
                    for term in rule.get("terms", []):
                        if term and term.casefold() in folded:
                            self._add(pack, rule, shot_id, term)
                elif kind == "max-length" and role == "title" and len(text) > int(rule.get("maxLength", 10**9)):
                    self._add(pack, rule, shot_id, text)
                elif kind == "required-substring":
                    self._required.append((pack, rule, str(shot_id)))

    def _add(self, pack, rule, shot_id, fragment: str) -> None:
        key = (pack.get("id"), rule.get("id"), str(shot_id), fragment)
        if key in self._seen:
            return
        self._seen.add(key)
        self.findings.append(
            {
                "pack": pack.get("id"),
                "ruleId": rule.get("id"),
                "severity": rule.get("severity"),
                "shotId": str(shot_id),
                "text": fragment,
                "message": (rule.get("message") or {}).get("zh", ""),
            }
        )

    def _executed(self, pack: dict) -> bool:
        return bool(pack.get("enabled") and pack.get("id") != "none" and pack.get("rules"))

    def finish(self) -> None:
        seen_rules = set()
        for pack, rule, shot_id in self._required:
            marker = (pack.get("id"), rule.get("id"), shot_id)
            if marker in seen_rules:
                continue
            seen_rules.add(marker)
            corpus = "\n".join(self._corpus.get(shot_id, [])).casefold()
            for term in rule.get("terms", []):
                if term and term.casefold() not in corpus:
                    self._add(pack, rule, shot_id, term)

    @property
    def passed(self) -> bool:
        return not any(item["severity"] == "error" for item in self.findings)

    def report(self) -> dict:
        self.finish()
        executed = any(self._executed(pack) for pack in self.packs)
        if not executed:
            summary = "没有执行词表"
        elif self.passed:
            summary = "未命中需要拦截的规则"
        else:
            summary = "命中需要拦截的规则"
        return {
            "version": repo_version(),
            "packs": [
                {
                    "id": pack.get("id"),
                    "enabled": bool(pack.get("enabled")),
                    "executed": self._executed(pack),
                }
                for pack in self.packs
            ],
            "pass": self.passed,
            "findings": list(self.findings),
            "summary": summary,
        }
