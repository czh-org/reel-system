"""标准样片生成必须用上 MiSans 与 Geist。"""

from __future__ import annotations

import unittest

from core.theme import FontFace
from generate_golden import assert_brand_fonts


class _Faces:
    def __init__(self, cjk: str, latin: str) -> None:
        self._cjk = cjk
        self._latin = latin

    def font(self, script: str, weight: int) -> FontFace:
        del weight
        name = self._cjk if script == "cjk" else self._latin
        return FontFace(name)


class BrandFontTest(unittest.TestCase):
    def test_misans_and_geist_pass(self) -> None:
        theme = _Faces("MiSans-Bold.ttf", "Geist-VariableFont_wght.ttf")
        assert_brand_fonts(theme)

    def test_noto_and_dejavu_fail(self) -> None:
        theme = _Faces("NotoSansCJK-Regular.ttc", "DejaVuSans.ttf")
        with self.assertRaises(SystemExit) as caught:
            assert_brand_fonts(theme)
        self.assertIn("MiSans", str(caught.exception))


if __name__ == "__main__":
    unittest.main()
