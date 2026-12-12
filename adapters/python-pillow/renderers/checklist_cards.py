"""步骤清单。卡片铺满安全区，标题和说明都用正文字号以上。"""

from __future__ import annotations

from core.canvas import Canvas
from core.theme import Theme
from renderers.common import below_title, span


def render(canvas: Canvas, theme: Theme, params: dict, elapsed: float, duration: float) -> None:
    view = below_title(canvas, theme, params.get("title") or "")
    progress = 0 if duration <= 0 else elapsed / duration
    steps = params["steps"]
    horizontal = view.w > view.h * 1.15
    gap = canvas.px(18)
    cells = view.split(len(steps), "x" if horizontal else "y", gap)
    for index, (cell, step) in enumerate(zip(cells, steps)):
        enter = span(progress, index * 0.12, 0.26 + index * 0.12, "eout")
        if enter <= 0:
            continue
        dy = (1 - min(enter, 1)) * canvas.px(28)
        box = (cell.x, cell.y + dy, cell.w, max(canvas.px(120), cell.h - canvas.px(4)))
        canvas.round_rect(box, canvas.px(28), fill=theme.rgba("surface"), outline=theme.rgba("grid"), width=canvas.px(3))
        radius = canvas.px(48)
        if horizontal:
            cx, cy = cell.x + cell.w / 2, cell.y + dy + radius + canvas.px(28)
            canvas.circle(cx, cy, radius, theme.rgba("primary"))
            canvas.draw_glyph_center(step["num"], cx, cy, radius * 2, theme.rgb("onColor"), weight=700)
            canvas.draw_text(step["title"], (cx, cy + radius + canvas.px(36)), role="subtitle", color=theme.rgb("ink"), anchor="mt", max_width=cell.w - canvas.px(24))
            canvas.draw_text(step["sub"], (cx, cy + radius + canvas.px(88)), role="body", color=theme.rgb("sub"), anchor="mt", max_width=cell.w - canvas.px(24))
            mark = canvas.px(44)
            mark_x, mark_y = cell.right - canvas.px(28) - mark, cell.y + dy + canvas.px(24)
        else:
            cy = cell.y + dy + box[3] / 2
            cx = cell.x + canvas.px(28) + radius
            canvas.circle(cx, cy, radius, theme.rgba("primary"))
            canvas.draw_glyph_center(step["num"], cx, cy, radius * 2, theme.rgb("onColor"), weight=700)
            text_x = cx + radius + canvas.px(24)
            canvas.draw_text(step["title"], (text_x, cy - canvas.px(6)), role="subtitle", color=theme.rgb("ink"), anchor="lb", max_width=cell.w * 0.62)
            canvas.draw_text(step["sub"], (text_x, cy + canvas.px(8)), role="body", color=theme.rgb("sub"), anchor="lt", max_width=cell.w * 0.62)
            mark = canvas.px(48)
            mark_x, mark_y = cell.right - canvas.px(36) - mark, cy - mark / 2
        check = span(progress, 0.16 + index * 0.12, 0.38 + index * 0.12, "eback")
        if check > 0:
            size = mark * min(max(check, 0.01), 1.06)
            canvas.circle(mark_x + size / 2, mark_y + size / 2, size / 2, theme.rgba("positive"))
            canvas.draw_icon("check", mark_x + size * 0.18, mark_y + size * 0.18, size * 0.64, theme.rgb("onColor"))
