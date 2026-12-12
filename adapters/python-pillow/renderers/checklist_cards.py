"""步骤清单。竖屏纵排，横屏横排，卡片依次进入并打勾。"""

from __future__ import annotations

from core.canvas import Canvas, View
from core.theme import Theme
from renderers.common import content_view, span


def render(canvas: Canvas, theme: Theme, params: dict, elapsed: float, duration: float) -> None:
    view = content_view(canvas, theme, params.get("title") or "", card=False)
    progress = 0 if duration <= 0 else elapsed / duration
    steps = params["steps"]
    horizontal = view.w > view.h * 1.15
    gap = canvas.px(16)
    cells = view.split(len(steps), "x" if horizontal else "y", gap)
    cap = canvas.px(240 if horizontal else 300)
    fitted = []
    for cell in cells:
        height = min(cell.h, cap)
        if horizontal:
            fitted.append(View(cell.x, cell.cy - height / 2, cell.w, height))
        else:
            fitted.append(View(cell.x, cell.y, cell.w, height))
    for index, (cell, step) in enumerate(zip(fitted, steps)):
        enter = span(progress, index * 0.14, 0.28 + index * 0.14, "eout")
        if enter <= 0:
            continue
        dy = (1 - min(enter, 1)) * canvas.px(22)
        box = (cell.x, cell.y + dy, cell.w, cell.h)
        canvas.round_rect(box, canvas.px(18), fill=theme.rgba("surface"), outline=theme.rgba("grid"), width=canvas.px(1.25))
        radius = canvas.px(26)
        if horizontal:
            cx, cy = cell.x + cell.w / 2, cell.y + dy + canvas.px(48)
            canvas.circle(cx, cy, radius, theme.rgba("primarySoft"))
            canvas.draw_text(step["num"], (cx, cy), role="numeral", color=theme.rgb("primary"), anchor="mm")
            canvas.draw_text(step["title"], (cx, cy + radius + canvas.px(28)), role="label", color=theme.rgb("ink"), anchor="mt", max_width=cell.w - canvas.px(16))
            canvas.draw_text(step["sub"], (cx, cy + radius + canvas.px(64)), role="caption", color=theme.rgb("sub"), anchor="mt", max_width=cell.w - canvas.px(16))
            mark_x = cell.right - canvas.px(42)
            mark_y = cell.y + dy + canvas.px(18)
        else:
            cy = cell.y + dy + cell.h / 2
            cx = cell.x + canvas.px(42)
            canvas.circle(cx, cy, radius, theme.rgba("primarySoft"))
            canvas.draw_text(step["num"], (cx, cy), role="numeral", color=theme.rgb("primary"), anchor="mm")
            text_x = cx + radius + canvas.px(18)
            canvas.draw_text(step["title"], (text_x, cy - canvas.px(4)), role="label", color=theme.rgb("ink"), anchor="lb", max_width=cell.w * 0.62)
            canvas.draw_text(step["sub"], (text_x, cy + canvas.px(6)), role="caption", color=theme.rgb("sub"), anchor="lt", max_width=cell.w * 0.62)
            mark_x = cell.right - canvas.px(48)
            mark_y = cy - canvas.px(14)
        check = span(progress, 0.18 + index * 0.14, 0.4 + index * 0.14, "eback")
        if check > 0:
            size = canvas.px(28) * min(max(check, 0.01), 1.08)
            canvas.draw_icon("check", mark_x, mark_y, size, theme.rgb("positive"))
