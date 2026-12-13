"""半透明填充要真正混合，卡片底下不能再出现实心色条。"""

from __future__ import annotations

import unittest

from core.canvas import Canvas, View
from core.io import repo_root
from core.theme import Theme


def _distance(a, b) -> int:
    return sum(abs(a[i] - b[i]) for i in range(3))


class CardAlphaTest(unittest.TestCase):
    def test_translucent_fill_blends(self) -> None:
        theme = Theme.load("editorial-light", root=repo_root())
        canvas = Canvas(theme, "1:1", supersample=1)
        canvas.fill_background()
        alpha = 0.5
        canvas.rect((120, 120, 200, 200), theme.rgba("ink", alpha))
        pixel = canvas.export().getpixel((220, 220))
        bg, ink = theme.rgb("bg"), theme.rgb("ink")
        expected = tuple(int(round(bg[i] * (1 - alpha) + ink[i] * alpha)) for i in range(3))
        self.assertLess(_distance(pixel, expected), 8)
        self.assertGreater(_distance(pixel, ink), 40)

    def test_card_has_no_offset_bar(self) -> None:
        for theme_id in ("editorial-light", "dark-tech"):
            theme = Theme.load(theme_id, root=repo_root())
            canvas = Canvas(theme, "1:1", supersample=1)
            canvas.fill_background()
            view = View(160, 160, 400, 280)
            canvas.card(view, theme)
            image = canvas.export()
            bg, ink = theme.rgb("bg"), theme.rgb("ink")
            below = image.getpixel((int(view.cx), int(view.bottom + 6)))
            self.assertLess(_distance(below, bg), 12, theme_id)
            self.assertGreater(_distance(below, ink), 80, theme_id)
            inside = image.getpixel((int(view.cx), int(view.cy)))
            self.assertLess(_distance(inside, theme.rgb("surface")), 12, theme_id)


if __name__ == "__main__":
    unittest.main()
