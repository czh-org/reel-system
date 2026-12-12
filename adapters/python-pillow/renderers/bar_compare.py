"""柱状对比。倍数柱把最后一根画成主角；堆叠柱用斜纹表示未利用。"""

from __future__ import annotations

from core.canvas import Canvas, View
from core.theme import Theme
from renderers.common import content_view, span
from renderers.grid import BAR, MARK, STACK, STROKE, TALL, WASH


def _bars(canvas: Canvas, theme: Theme, params: dict, progress: float, view: View) -> None:
    bars = params["bars"]
    last = len(bars) - 1
    values = [bar["value"] for bar in bars]
    peak = max([*values, params.get("baseline") or 0, 1e-6])
    footer = canvas.role_block("label") + canvas.space("lg")
    plot = View(view.x, view.y + canvas.space("sm"), view.w, max(80, view.h - footer - canvas.space("md")))
    baseline_y = plot.bottom
    canvas.line((plot.x, baseline_y), (plot.right, baseline_y), theme.rgb("ink"), canvas.px(STROKE))
    scale_max = peak * 1.12
    if params.get("baseline") is not None:
        y = baseline_y - plot.h * (params["baseline"] / scale_max)
        canvas.dashed_line((plot.x, y), (plot.right, y), theme.rgb("sub"), canvas.px(STROKE), canvas.space("sm"), canvas.space("xs"))
    slots = plot.split(len(bars), "x", canvas.space("lg"))
    for index, (slot, bar) in enumerate(zip(slots, bars)):
        grow = span(progress, 0.04 + index * 0.1, 0.42 + index * 0.12, "eback" if index == last else "eio")
        height = plot.h * (bar["value"] / scale_max) * min(grow, 1)
        width = min(slot.w * 0.62, canvas.px(BAR))
        x = slot.cx - width / 2
        y = baseline_y - height
        if index == last and height > canvas.px(WASH):
            canvas.glow_circle(slot.cx, y + canvas.space("md"), width * 0.85, theme.rgb(bar["color"]), 0.36)
        if height > 2:
            canvas.round_rect((x, y, width, height), canvas.space("sm"), fill=theme.rgba(bar["color"]))
            canvas.rect((x, baseline_y - min(height, canvas.space("md")), width, min(height, canvas.space("md"))), theme.rgba(bar["color"]))
        canvas.draw_text(bar["label"], (slot.cx, baseline_y + canvas.space("sm")), role="label", color=theme.rgb("ink"), anchor="mt", max_width=slot.w)
        if grow > 0.55 and height > 4:
            role = "heroNum" if index == last else "numeral"
            if height > canvas.px(TALL):
                canvas.draw_text(bar["finalText"], (slot.cx, y + canvas.space("lg")), role=role, color=theme.rgb("onColor"), anchor="mt")
            else:
                canvas.draw_text(bar["finalText"], (slot.cx, y - canvas.space("sm")), role=role, color=theme.rgb("ink"), anchor="mb")
    if params.get("summary") and progress > 0.72 and len(bars) <= 3:
        text = params["summary"]
        pill_w = canvas.space("lg") * max(4, len(text)) + canvas.space("lg")
        pill_h = canvas.space("2xl")
        x = view.x
        y = view.y
        canvas.pill((x, y, pill_w, pill_h), theme.rgba("ink"))
        canvas.draw_text(text, (x + pill_w / 2, y + pill_h / 2), role="body", color=canvas.text_on(theme.rgb("ink")), anchor="mm")


def _stacked(canvas: Canvas, theme: Theme, params: dict, progress: float, view: View) -> None:
    columns = params["columns"]
    hero = max(range(len(columns)), key=lambda index: columns[index]["used"])
    legend_h = canvas.space("xl")
    label_h = canvas.role_block("subtitle")
    plot = View(view.x, view.y + legend_h, view.w, max(80, view.h - legend_h - label_h - canvas.space("xs")))
    canvas.line((plot.x, plot.bottom), (plot.right, plot.bottom), theme.rgb("ink"), canvas.px(STROKE))
    slots = plot.split(len(columns), "x", canvas.space("xl"))
    grow = span(progress, 0.06, 0.7, "eio")
    for index, (slot, column) in enumerate(zip(slots, columns)):
        width = min(slot.w * 0.7, canvas.px(STACK))
        x = slot.cx - width / 2
        full = plot.h * 0.9
        used_h = full * (column["used"] / 100) * grow
        unused_h = full * (column["unused"] / 100) * grow
        if unused_h > 1:
            top = plot.bottom - used_h - unused_h
            canvas.hatch((x, top, width, unused_h), theme.rgba("neutral", 0.9), spacing=canvas.space("sm"), width=canvas.px(STROKE))
            canvas.round_rect((x, top, width, unused_h), canvas.space("xs"), outline=theme.rgba("neutralSoft"), width=canvas.px(STROKE))
        if used_h > 1:
            canvas.round_rect((x, plot.bottom - used_h, width, used_h), canvas.space("sm"), fill=theme.rgba("primary"))
            canvas.rect((x, plot.bottom - min(used_h, canvas.space("md")), width, min(used_h, canvas.space("md"))), theme.rgba("primary"))
        if index == hero and used_h > canvas.space("lg"):
            canvas.glow_circle(slot.cx, plot.bottom - used_h, width * 0.4, theme.rgb("primary"), 0.28)
        canvas.draw_text(column["label"], (slot.cx, plot.bottom + canvas.space("sm")), role="label", color=theme.rgb("ink"), anchor="mt")
        if grow > 0.75 and used_h > canvas.px(MARK):
            canvas.draw_text(params["usedLabel"], (slot.cx, plot.bottom - used_h / 2), role="body", color=theme.rgb("onColor"), anchor="mm")
    swatch = canvas.space("lg")
    canvas.round_rect((view.x, view.y, swatch, swatch), canvas.space("xs"), fill=theme.rgba("primary"))
    canvas.draw_text(params["usedLabel"], (view.x + swatch + canvas.space("xs"), view.y + swatch / 2), role="body", color=theme.rgb("ink"), anchor="lm")
    hatch_x = view.cx
    canvas.hatch((hatch_x, view.y, swatch, swatch), theme.rgba("neutral", 0.95), spacing=canvas.space("xs"), width=canvas.px(STROKE))
    canvas.draw_text(params["unusedLabel"], (hatch_x + swatch + canvas.space("xs"), view.y + swatch / 2), role="body", color=theme.rgb("sub"), anchor="lm")


def render(canvas: Canvas, theme: Theme, params: dict, elapsed: float, duration: float) -> None:
    view = content_view(canvas, theme, params.get("title") or "")
    progress = 0 if duration <= 0 else elapsed / duration
    if params.get("variant") == "stacked":
        _stacked(canvas, theme, params, progress, view)
    else:
        _bars(canvas, theme, params, progress, view)
