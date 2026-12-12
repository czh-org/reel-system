"""组件 id 到渲染函数的登记表。"""

from __future__ import annotations

from .bar_compare import render as render_bar
from .checklist_cards import render as render_checklist
from .circadian_arc import render as render_circadian
from .curve_compare import render as render_curve
from .iso_queue import render as render_iso
from .mechanisms import render as render_mechanisms
from .particle_ratio import render as render_particle

REGISTRY = {
    "curve-compare": render_curve,
    "bar-compare": render_bar,
    "particle-ratio": render_particle,
    "iso-queue": render_iso,
    "checklist-cards": render_checklist,
    "mechanisms": render_mechanisms,
    "circadian-arc": render_circadian,
}


def render_component(canvas, theme, component: str, params: dict, elapsed: float, duration: float) -> None:
    from core.errors import RenderError

    fn = REGISTRY.get(component)
    if fn is None:
        raise RenderError(f"没有渲染器：{component}")
    fn(canvas, theme, params, elapsed, duration)
