"""步骤清单。卡片按内容取高，整组在标题下垂直居中，不把空壳拉满安全区。"""

from __future__ import annotations

from core.canvas import Canvas, View
from core.theme import Theme
from renderers.common import below_title, centered_boxes, span
from renderers.grid import BLOCK, STROKE


def _card_metrics(canvas: Canvas) -> tuple[float, float, float, float, float]:
    line_gap = canvas.space("sm")
    stack = canvas.role_block("cardTitle") + line_gap + canvas.role_block("subtitle")
    badge = canvas.px(BLOCK)
    pad_y = canvas.space("xl")
    height = max(badge, stack) + pad_y * 2
    return height, badge, pad_y, line_gap, stack


def _paint(canvas: Canvas, theme: Theme, card: View, step: dict, enter: float, check: float) -> None:
    dy = (1 - min(enter, 1)) * canvas.space("lg")
    box = View(card.x, card.y + dy, card.w, card.h)
    canvas.round_rect(
        box.box,
        canvas.space("lg"),
        fill=theme.rgba("surface"),
        outline=theme.rgba("grid"),
        width=max(canvas.px(STROKE), 1),
    )
    _height, badge, _pad_y, line_gap, stack = _card_metrics(canvas)
    badge = min(badge, box.h - canvas.space("md"))
    mark = min(canvas.space("2xl"), badge * 0.58)
    pad_x = canvas.space("xl")
    cy = box.cy
    cx = box.x + pad_x + badge / 2
    canvas.circle(cx, cy, badge / 2, theme.rgba("primary"))
    canvas.draw_glyph_center(step["num"], cx, cy, badge, theme.rgb("onColor"), weight=700)
    check_cx = box.right - pad_x - mark / 2
    text_x = cx + badge / 2 + canvas.space("md")
    max_width = max(canvas.space("2xl"), check_cx - mark / 2 - canvas.space("sm") - text_x)
    top = cy - stack / 2
    canvas.draw_text(
        step["title"],
        (text_x, top),
        role="cardTitle",
        color=theme.rgb("ink"),
        anchor="lt",
        max_width=max_width,
    )
    canvas.draw_text(
        step["sub"],
        (text_x, top + canvas.role_block("cardTitle") + line_gap),
        role="subtitle",
        color=theme.rgb("sub"),
        anchor="lt",
        max_width=max_width,
    )
    if check <= 0:
        return
    size = mark * min(check, 1)
    canvas.circle(check_cx, cy, size / 2, theme.rgba("positive"))
    canvas.draw_icon("check", check_cx - size * 0.32, cy - size * 0.32, size * 0.64, theme.rgb("onColor"))


def render(canvas: Canvas, theme: Theme, params: dict, elapsed: float, duration: float) -> None:
    view = below_title(canvas, theme, params.get("title") or "")
    progress = 0 if duration <= 0 else elapsed / duration
    steps = params["steps"]
    count = len(steps)
    card_h, _badge, _pad_y, _line_gap, _stack = _card_metrics(canvas)
    gap = canvas.space("2xl")
    portrait = view.h >= view.w * 0.9
    if portrait:
        cards = centered_boxes(view, count, view.w, card_h, gap, "y")
    else:
        card_w = (view.w - gap * (count - 1)) / max(count, 1)
        cards = centered_boxes(view, count, card_w, card_h, gap, "x")
    for index, (card, step) in enumerate(zip(cards, steps)):
        enter = span(progress, index * 0.12, 0.26 + index * 0.12, "eout")
        if enter <= 0:
            continue
        tick = span(progress, 0.16 + index * 0.12, 0.38 + index * 0.12, "eback")
        _paint(canvas, theme, card, step, enter, tick)
