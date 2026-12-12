"""各渲染器共用的版式：标题、卡片和进入节奏。"""

from __future__ import annotations

from core.canvas import Canvas, View, clamp, easing
from core.theme import Theme


def span(progress: float, start: float, end: float, ease: str = "eout") -> float:
    if end <= start:
        return 1.0 if progress >= end else 0.0
    return easing(ease, clamp((progress - start) / (end - start)))


def content_view(canvas: Canvas, theme: Theme, title: str | None, *, card: bool = True) -> View:
    stage = canvas.stage_view().inset(canvas.px(4))
    if title:
        canvas.draw_text(
            title,
            (stage.x, stage.y),
            role="title",
            color=theme.rgb("ink"),
            anchor="lt",
            max_width=stage.w,
        )
        used = canvas.role_block("title") + canvas.px(18)
        stage = View(stage.x, stage.y + used, stage.w, max(1, stage.h - used))
    if card:
        return canvas.card(stage, theme)
    return stage


def legend(canvas: Canvas, theme: Theme, x: float, y: float, items: list[tuple[str, str]]) -> None:
    cursor = x
    swatch = canvas.px(16)
    for role, text in items:
        canvas.round_rect((cursor, y, swatch, swatch), canvas.px(4), fill=theme.rgba(role))
        box = canvas.draw_text(
            text,
            (cursor + swatch + canvas.px(8), y + swatch / 2),
            role="label",
            color=theme.rgb("ink"),
            anchor="lm",
        )
        cursor = box[0] + box[2] + canvas.px(22)
