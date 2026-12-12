"""柱状对比：倍数柱只强调最后一根；堆叠柱比较已利用和未利用。"""

from __future__ import annotations

from core.canvas import Canvas, View, lerp
from core.theme import Theme
from renderers.common import content_view, legend, span


def _bars(canvas: Canvas, theme: Theme, params: dict, progress: float, view: View) -> None:
    bars = params["bars"]
    last = len(bars) - 1
    values = [bar["value"] for bar in bars]
    peak = max([*values, params.get("baseline") or 0, 1e-6])
    scale_max = peak * 1.18
    label_h = canvas.role_block("label")
    plot = View(view.x, view.y, view.w, max(1, view.h - label_h - canvas.px(8)))
    baseline_y = plot.bottom
    canvas.line((plot.x, baseline_y), (plot.right, baseline_y), theme.rgb("grid"), canvas.px(1.5))
    if params.get("baseline") is not None:
        y = baseline_y - plot.h * (params["baseline"] / scale_max)
        canvas.dashed_line((plot.x, y), (plot.right, y), theme.rgb("neutral"), canvas.px(1.5), canvas.px(8), canvas.px(6))
    slots = plot.split(len(bars), "x", canvas.px(18))
    for index, (slot, bar) in enumerate(zip(slots, bars)):
        grow = span(progress, 0.06 + index * 0.08, 0.48 + index * 0.08, "eback" if index == last else "eout")
        grow = min(grow, 1.04)
        height = plot.h * (bar["value"] / scale_max) * min(grow, 1)
        width = min(slot.w * 0.62, canvas.px(120))
        x = slot.cx - width / 2
        y = baseline_y - height
        if index == last and height > 2:
            canvas.glow_circle(slot.cx, y + canvas.px(8), width * 0.72, theme.rgb(bar["color"]), 0.34)
        canvas.round_rect((x, y, width, max(height, 1)), canvas.px(10), fill=theme.rgba(bar["color"]))
        canvas.draw_text(bar["label"], (slot.cx, baseline_y + canvas.px(10)), role="label", color=theme.rgb("sub"), anchor="mt", max_width=slot.w)
        if grow > 0.72:
            role = "numeral" if index == last else "label"
            if y < plot.y + canvas.px(36):
                canvas.draw_text(bar["finalText"], (slot.cx, y + canvas.px(16)), role=role, color=theme.rgb("onColor"), anchor="mt")
            else:
                canvas.draw_text(bar["finalText"], (slot.cx, y - canvas.px(12)), role=role, color=theme.rgb("ink"), anchor="mb")
    if params.get("summary") and progress > 0.78 and len(bars) <= 3:
        canvas.draw_text(params["summary"], (view.right, view.y), role="caption", color=theme.rgb("ink"), anchor="rt")


def _stacked(canvas: Canvas, theme: Theme, params: dict, progress: float, view: View) -> None:
    columns = params["columns"]
    hero = max(range(len(columns)), key=lambda index: columns[index]["used"])
    legend(
        canvas,
        theme,
        view.x,
        view.y,
        [("primary", params["usedLabel"]), ("neutralSoft", params["unusedLabel"])],
    )
    label_h = canvas.role_block("label")
    plot = View(view.x, view.y + canvas.px(40), view.w, max(1, view.h - canvas.px(40) - label_h))
    slots = plot.split(len(columns), "x", canvas.px(36))
    grow = span(progress, 0.08, 0.62, "eout")
    for index, (slot, column) in enumerate(zip(slots, columns)):
        width = min(slot.w * 0.72, canvas.px(180))
        x = slot.cx - width / 2
        full = plot.h * 0.92
        y = plot.bottom - full
        canvas.round_rect((x, y, width, full), canvas.px(16), fill=theme.rgba("neutralSoft"))
        used_h = full * (column["used"] / 100) * grow
        if used_h > 1:
            canvas.round_rect((x, plot.bottom - used_h, width, used_h), canvas.px(16), fill=theme.rgba("primary"))
        if index == hero and used_h > 1:
            canvas.glow_circle(slot.cx, plot.bottom - used_h, width * 0.45, theme.rgb("primary"), 0.3)
        canvas.draw_text(column["label"], (slot.cx, plot.bottom + canvas.px(10)), role="label", color=theme.rgb("ink"), anchor="mt")
        if grow > 0.86:
            text_color = theme.rgb("onColor") if used_h > canvas.px(52) else theme.rgb("ink")
            text_y = plot.bottom - used_h / 2 if used_h > canvas.px(52) else plot.bottom - used_h - canvas.px(8)
            anchor = "mm" if used_h > canvas.px(52) else "mb"
            canvas.draw_text(f"{int(round(column['used']))}%", (slot.cx, text_y), role="numeral", color=text_color, anchor=anchor)


def render(canvas: Canvas, theme: Theme, params: dict, elapsed: float, duration: float) -> None:
    view = content_view(canvas, theme, params.get("title") or "")
    progress = 0 if duration <= 0 else elapsed / duration
    if params.get("variant") == "stacked":
        _stacked(canvas, theme, params, progress, view)
    else:
        _bars(canvas, theme, params, progress, view)
