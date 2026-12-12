"""把主题、场景和组件渲染成静帧或视频包。"""

from __future__ import annotations

import sys
from pathlib import Path

_ADAPTER = Path(__file__).resolve().parents[1]
if str(_ADAPTER) not in sys.path:
    sys.path.insert(0, str(_ADAPTER))

from core.canvas import Canvas, IconLibrary
from core.compliance import Auditor, load_packs
from core.errors import RenderError
from core.io import dump_json, load_json, repo_root, repo_version
from core.theme import Theme
from core.validate import TIER_SECONDS, load_schema, validate_scene
from core.video import VideoWriter
from renderers import render_component


def render_frame(
    theme: Theme,
    aspect: str,
    component: str,
    params: dict,
    elapsed: float,
    duration: float,
    *,
    pixel_scale: float = 1.0,
    supersample: int = 2,
    transparent: bool = False,
    icons: IconLibrary | None = None,
    auditor: Auditor | None = None,
    shot_id: str = "shot",
):
    canvas = Canvas(
        theme,
        aspect,
        pixel_scale=pixel_scale,
        supersample=supersample,
        transparent=transparent,
        icons=icons,
        auditor=auditor,
        shot_id=shot_id,
    )
    canvas.fill_background()
    render_component(canvas, theme, component, params, elapsed, duration)
    return canvas.export()


def _entries(scene: dict) -> list[dict]:
    if scene["mode"] == "broll":
        return [
            {
                "id": shot["id"],
                "component": shot["component"],
                "params": shot["params"],
                "start": shot["start"],
                "end": shot["end"],
                "cueIndex": None,
            }
            for shot in scene["shots"]
        ]
    return [
        {
            "id": cue["shot"]["id"],
            "component": cue["shot"]["component"],
            "params": cue["shot"]["params"],
            "start": cue["start"],
            "end": cue["end"],
            "cueIndex": cue["index"],
        }
        for cue in scene["cues"]
    ]


def _active(entries: list[dict], time: float, duration: float) -> dict | None:
    for entry in entries:
        if entry["start"] <= time < entry["end"]:
            return entry
        if time >= duration and entry["end"] == duration:
            return entry
    return None


def render_scene(
    scene: dict,
    out_dir: Path,
    *,
    override: Path | None = None,
    pixel_scale: float = 1.0,
    supersample: int = 2,
    root: Path | None = None,
) -> dict:
    root = root or repo_root()
    validate_scene(scene, root)
    theme = Theme.load(scene["theme"], override, root)
    packs = load_packs(scene["compliance"], root)
    auditor = Auditor(packs)
    auditor.prescan_scene(scene)
    entries = _entries(scene)
    duration = float(scene["duration"]["seconds"])
    fps = int(scene["fps"])
    frames = max(1, int(round(duration * fps)))
    alpha = scene["mode"] == "srt-package"
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    icons = IconLibrary(root)
    video_name = "overlay.webm" if alpha else "video.mp4"
    probe = Canvas(theme, scene["aspect"], pixel_scale=pixel_scale, supersample=1, transparent=alpha, icons=icons)
    with VideoWriter(out_dir / video_name, probe.w, probe.h, fps, alpha=alpha) as writer:
        for index in range(frames):
            time = duration if index == frames - 1 else index / fps
            entry = _active(entries, time, duration)
            if entry is None:
                blank = Canvas(theme, scene["aspect"], pixel_scale=pixel_scale, supersample=supersample, transparent=alpha, icons=icons)
                blank.fill_background()
                writer.write(blank.export())
                continue
            frame = render_frame(
                theme,
                scene["aspect"],
                entry["component"],
                entry["params"],
                time - entry["start"],
                entry["end"] - entry["start"],
                pixel_scale=pixel_scale,
                supersample=supersample,
                transparent=alpha,
                icons=icons,
                auditor=auditor,
                shot_id=entry["id"],
            )
            writer.write(frame)
    guide = {
        "version": repo_version(root),
        "mode": scene["mode"],
        "aspect": scene["aspect"],
        "fps": fps,
        "duration": duration,
        "theme": theme.id,
        "entries": [
            {
                "id": entry["id"],
                "component": entry["component"],
                "start": entry["start"],
                "end": entry["end"],
                "cueIndex": entry["cueIndex"],
                "note": load_schema(entry["component"], root)["title"]["zh"],
            }
            for entry in entries
        ],
    }
    dump_json(out_dir / "guide.json", guide)
    if scene["mode"] == "broll":
        frame = theme.frame(scene["aspect"])
        dump_json(
            out_dir / "scene.resolved.json",
            {
                "version": repo_version(root),
                "id": scene.get("id"),
                "mode": scene["mode"],
                "theme": theme.id,
                "overlay": theme.overlay_id,
                "aspect": scene["aspect"],
                "fps": fps,
                "duration": scene["duration"],
                "frame": {"width": frame["width"], "height": frame["height"]},
                "output": {"width": probe.w, "height": probe.h, "pixelScale": pixel_scale, "supersample": supersample, "adapter": "python-pillow"},
                "shots": [
                    {"id": entry["id"], "component": entry["component"], "start": entry["start"], "end": entry["end"], "params": entry["params"]}
                    for entry in entries
                ],
            },
        )
    report = auditor.report()
    dump_json(out_dir / "compliance-report.json", report)
    if not report["pass"]:
        raise RenderError("合规审计未通过，详见 compliance-report.json")
    return report


def render_scene_file(path: Path, out_dir: Path, **kwargs) -> dict:
    return render_scene(load_json(path), out_dir, **kwargs)


def synthetic_scene(component: str, params: dict, theme_id: str, aspect: str, tier: str, fps: int, packs: list[str]) -> dict:
    if tier not in TIER_SECONDS:
        raise RenderError(f"未知时长档 {tier}")
    seconds = TIER_SECONDS[tier]
    return {
        "id": f"{component}-render",
        "mode": "broll",
        "theme": theme_id,
        "aspect": aspect,
        "fps": fps,
        "duration": {"tier": tier, "seconds": seconds},
        "compliance": packs,
        "icons": "assets/icons/manifest.json",
        "shots": [{"id": "main", "component": component, "start": 0, "end": seconds, "params": params}],
    }
