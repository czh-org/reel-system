"""各渲染器共用的版式：大标题、强调条和铺满安全区的卡片。"""

from __future__ import annotations

from core.canvas import Canvas, View, clamp, easing
from core.theme import Theme


def span(progress: float, start: float, end: float, ease: str = "eout") -> float:
    if end <= start:
        return 1.0 if progress >= end else 0.0
    return easing(ease, clamp((progress - start) / (end - start)))


def below_title(canvas: Canvas, theme: Theme, title: str | None) -> View:
    """标题用 title 层级，下面留一条主色短杠，其余区域交给画面。"""
    stage = canvas.stage_view().inset(canvas.px(8))
    if not title:
        return stage
    canvas.draw_text(
        title,
        (stage.cx, stage.y),
        role="title",
        color=theme.rgb("ink"),
        anchor="mt",
        max_width=stage.w * 0.94,
    )
    block = canvas.role_block("title")
    canvas.round_rect(
        (stage.cx - canvas.px(32), stage.y + block - canvas.px(6), canvas.px(64), canvas.px(8)),
        canvas.px(4),
        fill=theme.rgba("primary"),
    )
    used = block + canvas.px(22)
    return View(stage.x, stage.y + used, stage.w, max(1, stage.h - used))


def content_view(canvas: Canvas, theme: Theme, title: str | None, *, card: bool = True) -> View:
    stage = below_title(canvas, theme, title)
    if card:
        return canvas.card(stage, theme)
    return stage


def legend(canvas: Canvas, theme: Theme, x: float, y: float, items: list[tuple[str, str]]) -> None:
    cursor = x
    swatch = canvas.px(28)
    for role, text in items:
        canvas.round_rect((cursor, y, swatch, swatch), canvas.px(6), fill=theme.rgba(role))
        box = canvas.draw_text(
            text,
            (cursor + swatch + canvas.px(12), y + swatch / 2),
            role="label",
            color=theme.rgb("ink"),
            anchor="lm",
        )
        cursor = box[0] + box[2] + canvas.px(28)
