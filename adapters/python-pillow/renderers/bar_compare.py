"""柱状对比。倍数柱把最后一根画成主角；堆叠柱用斜纹表示未利用。"""

from __future__ import annotations

from core.canvas import Canvas, View
from core.theme import Theme
from renderers.common import content_view, span


def _bars(canvas: Canvas, theme: Theme, params: dict, progress: float, view: View) -> None:
    bars = params["bars"]
    last = len(bars) - 1
    values = [bar["value"] for bar in bars]
    peak = max([*values, params.get("baseline") or 0, 1e-6])
    footer = canvas.role_block("label") + canvas.space("lg")
    plot = View(view.x, view.y + canvas.space("sm"), view.w, max(80, view.h - footer - canvas.space("md")))
    baseline_y = plot.bottom
    canvas.line((plot.x, baseline_y), (plot.right, baseline_y), theme.rgb("ink"), canvas.px(5))
    scale_max = peak * 1.12
    if params.get("baseline") is not None:
        y = baseline_y - plot.h * (params["baseline"] / scale_max)
        canvas.dashed_line((plot.x, y), (plot.right, y), theme.rgb("sub"), canvas.px(3), canvas.space("sm"), canvas.space("xs"))
    slots = plot.split(len(bars), "x", canvas.space("lg"))
    for index, (slot, bar) in enumerate(zip(slots, bars)):
        grow = span(progress, 0.04 + index * 0.1, 0.42 + index * 0.12, "eback" if index == last else "eio")
        height = plot.h * (bar["value"] / scale_max) * min(grow, 1)
        width = min(slot.w * 0.62, canvas.px(240))
        x = slot.cx - width / 2
        y = baseline_y - height
        if index == last and height > canvas.px(40):
            canvas.glow_circle(slot.cx, y + canvas.px(20), width * 0.85, theme.rgb(bar["color"]), 0.36)
        if height > 2:
            canvas.round_rect((x, y, width, height), canvas.space("sm"), fill=theme.rgba(bar["color"]))
            canvas.rect((x, baseline_y - min(height, canvas.px(24)), width, min(height, canvas.px(24))), theme.rgba(bar["color"]))
        canvas.draw_text(bar["label"], (slot.cx, baseline_y + canvas.px(16)), role="label", color=theme.rgb("ink"), anchor="mt", max_width=slot.w)
        if grow > 0.55 and height > 4:
            role = "heroNum" if index == last else "numeral"
            if height > canvas.px(150):
                canvas.draw_text(bar["finalText"], (slot.cx, y + canvas.space("lg")), role=role, color=theme.rgb("onColor"), anchor="mt")
            else:
                canvas.draw_text(bar["finalText"], (slot.cx, y - canvas.px(16)), role=role, color=theme.rgb("ink"), anchor="mb")
    if params.get("summary") and progress > 0.72 and len(bars) <= 3:
        text = params["summary"]
        pill_w = canvas.space("lg") * max(4, len(text)) + canvas.space("lg")
        pill_h = canvas.px(64)
        x = view.x
        y = view.y
        canvas.pill((x, y, pill_w, pill_h), theme.rgba("ink"))
        canvas.draw_text(text, (x + pill_w / 2, y + pill_h / 2), role="body", color=canvas.text_on(theme.rgb("ink")), anchor="mm")


def _stacked(canvas: Canvas, theme: Theme, params: dict, progress: float, view: View) -> None:
    columns = params["columns"]
    hero = max(range(len(columns)), key=lambda index: columns[index]["used"])
    legend_h = canvas.px(48)
    label_h = canvas.role_block("subtitle")
    plot = View(view.x, view.y + legend_h, view.w, max(80, view.h - legend_h - label_h - canvas.px(8)))
    canvas.line((plot.x, plot.bottom), (plot.right, plot.bottom), theme.rgb("ink"), canvas.px(5))
    slots = plot.split(len(columns), "x", canvas.px(48))
    grow = span(progress, 0.06, 0.7, "eio")
    for index, (slot, column) in enumerate(zip(slots, columns)):
        width = min(slot.w * 0.7, canvas.px(280))
        x = slot.cx - width / 2
        full = plot.h * 0.9
        used_h = full * (column["used"] / 100) * grow
        unused_h = full * (column["unused"] / 100) * grow
        if unused_h > 1:
            top = plot.bottom - used_h - unused_h
            canvas.hatch((x, top, width, unused_h), theme.rgba("neutral", 0.9), spacing=canvas.px(16), width=canvas.px(4))
            canvas.round_rect((x, top, width, unused_h), canvas.px(8), outline=theme.rgba("neutralSoft"), width=canvas.px(3))
        if used_h > 1:
            canvas.round_rect((x, plot.bottom - used_h, width, used_h), canvas.px(16), fill=theme.rgba("primary"))
            canvas.rect((x, plot.bottom - min(used_h, canvas.px(20)), width, min(used_h, canvas.px(20))), theme.rgba("primary"))
        if index == hero and used_h > canvas.px(30):
            canvas.glow_circle(slot.cx, plot.bottom - used_h, width * 0.4, theme.rgb("primary"), 0.28)
        canvas.draw_text(column["label"], (slot.cx, plot.bottom + canvas.space("sm")), role="label", color=theme.rgb("ink"), anchor="mt")
        if grow > 0.75 and used_h > canvas.px(70):
            canvas.draw_text(params["usedLabel"], (slot.cx, plot.bottom - used_h / 2), role="body", color=theme.rgb("onColor"), anchor="mm")
    swatch = canvas.space("lg")
    canvas.round_rect((view.x, view.y, swatch, swatch), canvas.space("xs"), fill=theme.rgba("primary"))
    canvas.draw_text(params["usedLabel"], (view.x + swatch + canvas.space("xs"), view.y + swatch / 2), role="body", color=theme.rgb("ink"), anchor="lm")
    hatch_x = view.cx
    canvas.hatch((hatch_x, view.y, swatch, swatch), theme.rgba("neutral", 0.95), spacing=canvas.px(8), width=canvas.px(3))
    canvas.draw_text(params["unusedLabel"], (hatch_x + swatch + canvas.space("xs"), view.y + swatch / 2), role="body", color=theme.rgb("sub"), anchor="lm")


def render(canvas: Canvas, theme: Theme, params: dict, elapsed: float, duration: float) -> None:
    view = content_view(canvas, theme, params.get("title") or "")
    progress = 0 if duration <= 0 else elapsed / duration
    if params.get("variant") == "stacked":
        _stacked(canvas, theme, params, progress, view)
    else:
        _bars(canvas, theme, params, progress, view)
