"""各渲染器共用的版式：纯文字标题和内容驱动的卡片。"""

from __future__ import annotations

from core.canvas import Canvas, View, clamp, easing
from core.theme import Theme


def span(progress: float, start: float, end: float, ease: str = "eout") -> float:
    if end <= start:
        return 1.0 if progress >= end else 0.0
    return easing(ease, clamp((progress - start) / (end - start)))


def below_title(canvas: Canvas, theme: Theme, title: str | None) -> View:
    """标题只用 title 层级的纯文字，下面留一档栅格空隙，不加装饰线。"""
    stage = canvas.stage_view().inset(canvas.space("xs"))
    if not title:
        return stage
    box = canvas.draw_text(
        title,
        (stage.cx, stage.y),
        role="title",
        color=theme.rgb("ink"),
        anchor="mt",
        max_width=stage.w * 0.94,
    )
    used = max(canvas.role_block("title"), box[3]) + canvas.space("md")
    return View(stage.x, stage.y + used, stage.w, max(1, stage.h - used))


def content_view(canvas: Canvas, theme: Theme, title: str | None, *, card: bool = True) -> View:
    stage = below_title(canvas, theme, title)
    if card:
        return canvas.card(stage, theme)
    return stage


def centered_boxes(
    view: View,
    count: int,
    item_w: float,
    item_h: float,
    gap: float,
    axis: str = "y",
) -> list[View]:
    """按内容尺寸排一组盒子，并在容器里居中。放不下时整组等比缩小，不把单张拉满容器。"""
    if count <= 0:
        return []
    item_w = max(1.0, item_w)
    item_h = max(1.0, item_h)
    gap = max(0.0, gap)
    along = item_h if axis == "y" else item_w
    total = along * count + gap * (count - 1)
    cross = item_w if axis == "y" else item_h
    cross_limit = view.w if axis == "y" else view.h
    along_limit = view.h if axis == "y" else view.w
    if total > along_limit or cross > cross_limit:
        scale = min(along_limit / total, cross_limit / cross)
        item_w *= scale
        item_h *= scale
        gap *= scale
        total = (item_h if axis == "y" else item_w) * count + gap * (count - 1)
    if axis == "y":
        x = view.x + (view.w - item_w) / 2
        y = view.y + (view.h - total) / 2
        return [View(x, y + index * (item_h + gap), item_w, item_h) for index in range(count)]
    x = view.x + (view.w - total) / 2
    y = view.y + (view.h - item_h) / 2
    return [View(x + index * (item_w + gap), y, item_w, item_h) for index in range(count)]


def centered_stack(view: View, count: int, item_h: float, gap: float) -> list[View]:
    """竖向内容栈。宽度用满容器，高度按内容，整组垂直居中。"""
    return centered_boxes(view, count, view.w, item_h, gap, "y")


def content_card(canvas: Canvas, theme: Theme, view: View, design_h: float, design_w: float = 1080) -> View:
    """按设计稿宽高比取一张卡片，放不下时缩小，并在剩余区域里垂直居中。"""
    pad = canvas.space("lg")
    inner_w = max(1.0, view.w - 2 * pad)
    outer_h = inner_w * (design_h / design_w) + 2 * pad
    frame = centered_stack(view, 1, outer_h, 0)[0]
    return canvas.card(frame, theme)


def content_pair(canvas: Canvas, theme: Theme, view: View, design_h: float, design_w: float = 1080) -> tuple[View, View]:
    """上下两张内容卡片。组间距比卡片内边距大一档。"""
    pad = canvas.space("lg")
    gap = canvas.space("xl")
    inner_w = max(1.0, view.w - 2 * pad)
    outer_h = inner_w * (design_h / design_w) + 2 * pad
    top, bottom = centered_stack(view, 2, outer_h, gap)
    return canvas.card(top, theme), canvas.card(bottom, theme)


def legend(canvas: Canvas, theme: Theme, x: float, y: float, items: list[tuple[str, str]]) -> None:
    cursor = x
    swatch = canvas.space("lg")
    for role, text in items:
        canvas.round_rect((cursor, y, swatch, swatch), canvas.space("xs"), fill=theme.rgba(role))
        box = canvas.draw_text(
            text,
            (cursor + swatch + canvas.space("sm"), y + swatch / 2),
            role="label",
            color=theme.rgb("ink"),
            anchor="lm",
        )
        cursor = box[0] + box[2] + canvas.space("lg")
