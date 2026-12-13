"""超宽文字先换行，字号不得低于 min_size。"""

from __future__ import annotations

import unittest

from core.canvas import Canvas
from core.errors import RenderError
from core.io import repo_root
from core.theme import Theme


def _canvas(role_ready: bool = True) -> tuple[Canvas, Theme]:
    del role_ready
    theme = Theme.load("editorial-light", root=repo_root())
    canvas = Canvas(theme, "9:16", supersample=1)
    canvas.fill_background()
    return canvas, theme


class TextFitTest(unittest.TestCase):
    def test_wraps_without_shrinking_below_role_size(self) -> None:
        canvas, _theme = _canvas()
        single = canvas.draw_text("甲", (40, 80), role="body", anchor="lt")
        wrapped = canvas.draw_text("甲乙丙丁戊己", (40, 200), role="body", anchor="lt", max_width=single[2] * 2.1)
        self.assertGreater(wrapped[3], single[3] * 2)
        lines = round(wrapped[3] / single[3])
        self.assertGreaterEqual(lines, 3)
        self.assertAlmostEqual(wrapped[3] / lines, single[3], delta=1.5)

    def test_shrinks_down_to_min_size_when_a_token_cannot_wrap(self) -> None:
        canvas, theme = _canvas()
        word = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        spec = theme.role("title")
        floor = canvas.px(theme.min_size())
        role_size = canvas.px(spec["size"])
        at_floor = canvas._text_width(word, floor, int(spec["weight"]))
        at_role = canvas._text_width(word, role_size, int(spec["weight"]))
        self.assertGreater(at_role, at_floor * 1.8)
        tight = at_floor * 1.04
        fitted = canvas.draw_text(word, (20, 160), role="title", anchor="lt", max_width=tight)
        self.assertLessEqual(fitted[2], tight + 1.0)
        self.assertGreaterEqual(fitted[2], at_floor * 0.92)

    def test_impossible_overflow_raises(self) -> None:
        canvas, _theme = _canvas()
        word = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        with self.assertRaises(RenderError) as caught:
            canvas.draw_text(word, (20, 40), role="title", anchor="lt", max_width=8)
        message = str(caught.exception)
        self.assertIn(word, message)
        self.assertIn("8.0", message)
        self.assertIn("24", message)


if __name__ == "__main__":
    unittest.main()
