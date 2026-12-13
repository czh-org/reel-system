"""胶囊按真实字宽留白，文字不裁切，也不在胶囊外再画一遍。"""

from __future__ import annotations

import unittest

from core.canvas import Canvas
from core.io import repo_root
from core.theme import Theme


def _distance(a, b) -> int:
    return sum(abs(int(a[i]) - int(b[i])) for i in range(3))


class PillLabelTest(unittest.TestCase):
    def test_padding_covers_measured_text(self) -> None:
        theme = Theme.load("editorial-light", root=repo_root())
        canvas = Canvas(theme, "1:1", supersample=1)
        canvas.fill_background()
        text = "面积更大"
        spec = theme.role("label")
        size = max(canvas.px(theme.min_size()), canvas.px(spec["size"]))
        weight = int(spec["weight"])
        text_w = canvas._text_width(text, size, weight)
        _width, ascent, descent, _pieces = canvas._layout_line(text, size, weight)
        text_h = (ascent + descent) / canvas.ss
        pad_x = max(canvas.space("lg"), size * 0.85)
        pad_y = max(canvas.space("sm"), size * 0.42)
        box = canvas.draw_pill_label(text, (540, 540), fill=theme.rgba("ink"))
        self.assertGreaterEqual(box[2] + 0.5, text_w + 2 * pad_x)
        self.assertGreaterEqual(box[3] + 0.5, text_h + 2 * pad_y)
        image = canvas.export()
        bg = theme.rgb("bg")
        ink = theme.rgb("ink")
        outside = image.getpixel((max(0, int(box[0] - 4)), int(box[1] + box[3] / 2)))
        self.assertLess(_distance(outside, bg), 12)
        row = int(box[1] + box[3] / 2)
        glyphs = []
        for x in range(int(box[0]) + 1, int(box[0] + box[2]) - 1):
            if _distance(image.getpixel((x, row)), ink) > 40:
                glyphs.append(x)
        self.assertGreater(len(glyphs), 4)
        self.assertGreaterEqual(glyphs[0], box[0] + pad_x * 0.35)
        self.assertLessEqual(glyphs[-1], box[0] + box[2] - pad_x * 0.35)


if __name__ == "__main__":
    unittest.main()
