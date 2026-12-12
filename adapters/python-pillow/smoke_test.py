#!/usr/bin/env python3
"""参考适配器冒烟：关键帧、1 秒视频、合规审计和图标绘制。

全部写到临时目录，不往仓库里留成片。
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np

from core.canvas import Canvas, IconLibrary, easing
from core.compliance import Auditor, load_packs
from core.engine import render_frame, render_scene
from core.errors import RenderError
from core.io import repo_root
from core.theme import Theme, resolve_theme
from core.validate import component_dirs, load_case, validate_params, validate_scene
from core.video import VideoWriter, contact_sheet, make_strip

FRACTION = {
    ("curve-compare", "default"): 1.0,
    ("bar-compare", "multiplier"): 1.0,
    ("bar-compare", "stacked"): 1.0,
    ("particle-ratio", "default"): 1.0,
    ("iso-queue", "default"): 0.22,
    ("checklist-cards", "default"): 1.0,
    ("mechanisms", "channel-transport"): 0.45,
    ("mechanisms", "shell-assembly"): 0.85,
    ("mechanisms", "barrier-crossing"): 0.5,
    ("mechanisms", "structure-compare"): 0.8,
    ("mechanisms", "micro-view"): 0.7,
    ("circadian-arc", "default"): 1.0,
}


def check(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(f"失败：{message}")


def std(image) -> float:
    return float(np.asarray(image.convert("RGB")).std())


def main() -> int:
    root = repo_root()
    icons = IconLibrary(root)
    light = Theme.load("editorial-light", root=root)
    dark = Theme.load("dark-tech", root=root)
    sample = root / "examples" / "themes" / "account-override.sample.json"
    override = Theme.load(None, sample, root)
    check(easing("smooth", 0.3) == 0.3, "linear 缓动应保持原值")
    check(easing("eout", 0.25) > 0.25, "eout 应快于线性")
    check(easing("eback", 0.55) > 1.0, "eback 应有轻微过冲")
    check(light.rgb("primary") != override.rgb("primary"), "账号覆盖应改掉主色")
    check(light.rgb("ink") == override.rgb("ink"), "未覆盖的角色应保持不变")
    check(light.font("cjk", 400).path, "中文字体回退链没有解析出文件")
    check(light.font("latin", 700).path, "拉丁字体回退链没有解析出文件")
    check(len(icons.ids) >= 24, "图标少于 24 个")
    for icon_id in icons.ids:
        sprite = icons.sprite(icon_id, 48, light.rgb("ink"))
        alpha = np.asarray(sprite.getchannel("A"))
        check(int((alpha > 16).sum()) > 24, f"图标 {icon_id} 没有画出来")
    print(f"[PASS] 图标 {len(icons.ids)} 个可栅格化")

    try:
        resolve_theme({"a": {"id": "a", "extends": "b"}, "b": {"id": "b", "extends": "a"}}, "a")
        raise SystemExit("失败：循环继承没有被拦住")
    except RenderError:
        pass
    try:
        validate_params("circadian-arc", {"phases": [{"id": "night", "label": "夜", "icon": "no-such"}], "showTrack": True}, root)
        raise SystemExit("失败：未登记图标没有被拦住")
    except RenderError:
        pass
    try:
        bad = {"title": "看趋势🙂", "xLabel": "时间", "series": []}
        validate_params("curve-compare", bad, root)
        raise SystemExit("失败：表情符号没有被拦住")
    except RenderError:
        pass
    try:
        load_packs(["missing-pack"], root)
        raise SystemExit("失败：未知合规包没有被拦住")
    except RenderError:
        pass
    print("[PASS] 非法输入会在出片前停止")

    none = Auditor(load_packs(["none"], root))
    none.observe("shot", "看趋势")
    none_report = none.report()
    check(none_report["pass"] and none_report["summary"] == "没有执行词表", "空包报告不正确")
    blocked = Auditor(load_packs(["example-general-cn"], root))
    blocked.observe("shot", "这是百分之百有效的说法")
    blocked_report = blocked.report()
    check(not blocked_report["pass"], "禁用词没有让审计失败")
    check(blocked_report["findings"][0]["ruleId"] == "absolute-promise", "命中的规则 id 不正确")
    check(blocked_report["findings"][0]["shotId"] == "shot", "命中没有写到镜头 id")
    print("[PASS] 合规审计")

    canvas = Canvas(light, "1:1", pixel_scale=0.4, supersample=2, icons=icons)
    canvas.fill_background()
    canvas.round_rect((24, 24, 120, 64), 12, fill=light.rgba("surface"), outline=light.rgba("grid"), width=2)
    canvas.pill((24, 110, 140, 36), light.rgba("primary"))
    canvas.glow_circle(240, 70, 28, light.rgb("accent"), 0.45)
    canvas.arrow((24, 180), (150, 180), light.rgb("ink"), 3)
    canvas.dashed_line((24, 220), (170, 220), light.rgb("neutral"), 2, 10, 7)
    canvas.hatch((200, 150, 90, 60), light.rgba("primary", 0.85), spacing=8)
    canvas.check_mark((24, 250, 40, 40), light.rgb("positive"))
    canvas.cross_mark((80, 250, 40, 40), light.rgb("negative"))
    canvas.draw_icon("sun", 200, 240, 42, light.rgb("accent"))
    canvas.draw_icon("moon", 260, 240, 42, light.rgb("primary"))
    canvas.draw_text("方案甲 12", (24, 320), role="label", color=light.rgb("ink"))
    check(std(canvas.export()) > 8, "绘图原语没有形成可见画面")
    print("[PASS] 画布原语")

    with tempfile.TemporaryDirectory(prefix="reel-smoke-") as temp_name:
        temp = Path(temp_name)
        keyframes = []
        for theme in (light, dark):
            for folder in component_dirs(root).values():
                component = folder.name
                for case_id, fraction in [(key[1], value) for key, value in FRACTION.items() if key[0] == component]:
                    params = load_case(component, case_id, root)
                    image = render_frame(
                        theme,
                        "9:16",
                        component,
                        params,
                        6 * fraction,
                        6,
                        pixel_scale=0.32,
                        supersample=2,
                        icons=icons,
                        shot_id=case_id,
                    )
                    check(std(image) > 6, f"{theme.id} {component}/{case_id} 画面过空")
                    dest = temp / f"{theme.id}-{component}-{case_id}.webp"
                    image.save(dest, "WEBP", quality=70)
                    check(dest.stat().st_size > 600, f"{dest.name} 文件过小")
                    keyframes.append(image)
            wide = render_frame(
                theme,
                "16:9",
                "circadian-arc",
                load_case("circadian-arc", "default", root),
                6,
                6,
                pixel_scale=0.36,
                supersample=2,
                icons=icons,
            )
            check(wide.size[0] > wide.size[1], "16:9 昼夜弧线没有横过来")
        day_light = render_frame(light, "9:16", "circadian-arc", load_case("circadian-arc", "default", root), 6, 6, pixel_scale=0.32, supersample=2, icons=icons)
        day_dark = render_frame(dark, "9:16", "circadian-arc", load_case("circadian-arc", "default", root), 6, 6, pixel_scale=0.32, supersample=2, icons=icons)
        delta = np.abs(np.asarray(day_light).astype(int) - np.asarray(day_dark).astype(int)).mean()
        check(delta > 12, "双主题昼夜弧线看起来没有区别")
        print(f"[PASS] 关键帧 {len(keyframes)} 张，含双主题与 16:9")

        video_path = temp / "one-second.mp4"
        sample = Canvas(light, "1:1", pixel_scale=0.4, supersample=2, icons=icons)
        with VideoWriter(video_path, sample.w, sample.h, 15) as writer:
            params = load_case("curve-compare", "default", root)
            for index in range(15):
                frame = render_frame(
                    light,
                    "1:1",
                    "curve-compare",
                    params,
                    index / 14,
                    1,
                    pixel_scale=0.4,
                    supersample=2,
                    icons=icons,
                )
                writer.write(frame)
        check(video_path.stat().st_size > 1000, "1 秒视频过小")
        probe = subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=codec_name,pix_fmt",
                "-of",
                "default=nw=1",
                str(video_path),
            ],
            text=True,
        )
        check("codec_name=h264" in probe and "pix_fmt=yuv420p" in probe, f"视频编码不符合约定：{probe}")
        print("[PASS] 1 秒 H.264 视频")

        scene = {
            "id": "smoke-broll",
            "mode": "broll",
            "theme": "dark-tech",
            "aspect": "1:1",
            "fps": 30,
            "duration": {"tier": "short", "seconds": 3},
            "compliance": ["none"],
            "icons": "assets/icons/manifest.json",
            "shots": [
                {
                    "id": "bars",
                    "component": "bar-compare",
                    "start": 0,
                    "end": 3,
                    "params": load_case("bar-compare", "multiplier", root),
                }
            ],
        }
        bundle = temp / "bundle"
        report = render_scene(scene, bundle, pixel_scale=0.28, supersample=2, root=root)
        check(report["pass"], "示例场景合规没有通过")
        for name in ("video.mp4", "guide.json", "scene.resolved.json", "compliance-report.json"):
            check((bundle / name).is_file(), f"B-roll 包缺少 {name}")
        try:
            broken = dict(scene)
            broken["duration"] = {"tier": "short", "seconds": 4}
            validate_scene(broken, root)
            raise SystemExit("失败：时长档和秒数不一致时仍继续")
        except RenderError:
            pass

        overlay_scene = {
            "id": "smoke-overlay",
            "mode": "srt-package",
            "theme": "editorial-light",
            "aspect": "16:9",
            "fps": 30,
            "duration": {"tier": "short", "seconds": 3},
            "compliance": ["example-general-cn"],
            "icons": "assets/icons/manifest.json",
            "cues": [
                {
                    "index": 1,
                    "start": 0,
                    "end": 3,
                    "text": "先看节奏变化",
                    "shot": {
                        "id": "day",
                        "component": "circadian-arc",
                        "params": load_case("circadian-arc", "default", root),
                    },
                }
            ],
        }
        overlay = temp / "overlay"
        overlay_report = render_scene(overlay_scene, overlay, pixel_scale=0.28, supersample=2, root=root)
        check(overlay_report["pass"], "字幕包装合规没有通过")
        check((overlay / "overlay.webm").stat().st_size > 1000, "透明叠加过小")
        check((overlay / "guide.json").is_file() and (overlay / "compliance-report.json").is_file(), "叠加包缺少对照表或合规报告")
        print("[PASS] 场景包与透明叠加")

        make_strip(keyframes[:4], temp / "strip.webp", height=120)
        contact_sheet(keyframes[:4], temp / "sheet.webp", columns=2, labels=["a", "b", "c", "d"])
        check((temp / "strip.webp").stat().st_size > 500, "抽帧条没有写出")
        check((temp / "sheet.webp").stat().st_size > 500, "拼版没有写出")

    cli = Path(__file__).resolve().parent / "cli.py"
    listed = subprocess.check_output([sys.executable, str(cli), "list"], text=True)
    check("circadian-arc" in listed and "editorial-light" in listed and "dark-tech" in listed, "list 没有列全主题和母题")
    print("[PASS] 命令行 list")
    print("全部通过。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
