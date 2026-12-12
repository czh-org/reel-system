"""px() 数字字面量检查：样例失败，命名 Token 通过。"""

from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path


def _checks():
    root = Path(__file__).resolve().parents[3]
    path = root / "checks" / "run_all.py"
    spec = importlib.util.spec_from_file_location("reel_checks_px", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("无法加载 checks/run_all.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class PxLiteralTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.checks = _checks()

    def test_numeric_literal_fails(self) -> None:
        hits = self.checks.px_numeric_literals("def paint(canvas):\n    canvas.px(28)\n")
        self.assertEqual(len(hits), 1)
        self.assertEqual(hits[0][0], 2)
        self.assertIn("28", hits[0][1])

    def test_conditional_literals_fail(self) -> None:
        source = "def paint(canvas, on):\n    canvas.px(64 if on else 52)\n"
        hits = self.checks.px_numeric_literals(source)
        self.assertEqual(len(hits), 1)

    def test_registry_keys(self) -> None:
        source = 'REGISTRY = {\n    "curve-compare": render_curve,\n    "bar-compare": render_bar,\n}\n'
        self.assertEqual(self.checks.registry_component_ids(source), ["curve-compare", "bar-compare"])
        self.assertIsNone(self.checks.registry_component_ids("REGISTRY = [1]\n"))

    def test_named_token_passes(self) -> None:
        source = "def paint(canvas):\n    canvas.px(STROKE)\n    canvas.px(ICON if on else ICON_OFF)\n"
        self.assertEqual(self.checks.px_numeric_literals(source), [])


if __name__ == "__main__":
    unittest.main()
