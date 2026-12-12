#!/usr/bin/env python3
"""参考渲染适配器命令行：list、still、render、render-scene。"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from core.compliance import Auditor, load_packs
from core.engine import render_frame, render_scene, render_scene_file, synthetic_scene
from core.errors import RenderError
from core.io import load_json, repo_root
from core.theme import Theme, load_catalog
from core.validate import component_dirs, load_case, validate_params
from core.video import _save


def _add_font_dir(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--font-dir", type=Path, help="字体目录。设置后优先于环境变量 REEL_FONT_DIR")


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--theme", default="editorial-light", help="生产主题 id，例如 editorial-light、dark-tech。教学主题请用 --override")
    parser.add_argument("--override", type=Path, help="可选的主题覆盖 JSON")
    parser.add_argument("--aspect", default="9:16", choices=["9:16", "16:9", "1:1", "4:5"])
    parser.add_argument("--compliance", action="append", help="合规包 id，可重复。默认 none")
    parser.add_argument("--pixel-scale", type=float, default=1.0, help="相对主题参考像素的缩放，1 为全尺寸")
    parser.add_argument("--supersample", type=int, default=2, help="超采样倍数，默认 2")
    _add_font_dir(parser)


def _params(args, root: Path) -> dict:
    if args.params:
        data = load_json(args.params)
        if "params" in data and "title" not in data and "variant" not in data:
            data = data["params"]
        return data
    return load_case(args.component, args.case, root)


def cmd_list(_args) -> int:
    root = repo_root()
    print("主题")
    for theme_id, data in load_catalog(root).items():
        name = (data.get("name") or {}).get("zh", "")
        parent = data.get("extends")
        extra = f"（继承 {parent}）" if parent else ""
        print(f"  {theme_id}  {name}{extra}")
    example_dir = root / "examples" / "themes"
    if example_dir.is_dir():
        print("示例主题（不在生产目录）")
        for path in sorted(example_dir.glob("*.json")):
            data = load_json(path)
            name = (data.get("name") or {}).get("zh", "")
            print(f"  {data.get('id')}  {name}  {path.relative_to(root).as_posix()}")
    print("组件")
    for component, folder in component_dirs(root).items():
        example = load_json(folder / "example.json")
        cases = ", ".join(case["id"] for case in example.get("cases", []))
        schema = load_json(folder / "schema.json")
        print(f"  {component}  {schema['title']['zh']}  用例: {cases}")
    manifest = load_json(root / "assets" / "icons" / "manifest.json")
    print(f"图标  {len(manifest['icons'])} 个")
    print("合规包  none, example-general-cn")
    return 0


def cmd_still(args) -> int:
    root = repo_root()
    params = _params(args, root)
    validate_params(args.component, params, root)
    theme = Theme.load(args.theme, args.override, root)
    packs = load_packs(args.compliance or ["none"], root)
    auditor = Auditor(packs)
    auditor.prescan_scene(
        {
            "mode": "broll",
            "shots": [{"id": "main", "component": args.component, "params": params}],
        }
    )
    seconds = theme.seconds(args.tier)
    image = render_frame(
        theme,
        args.aspect,
        args.component,
        params,
        seconds * args.at,
        seconds,
        pixel_scale=args.pixel_scale,
        supersample=args.supersample,
        auditor=auditor,
        shot_id="main",
    )
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    _save(image, out)
    report = auditor.report()
    print(f"静帧 {out}  {image.size[0]}×{image.size[1]}  合规 {report['summary']}")
    if not report["pass"]:
        raise RenderError("合规审计未通过")
    return 0


def cmd_render(args) -> int:
    root = repo_root()
    params = _params(args, root)
    scene = synthetic_scene(args.component, params, args.theme, args.aspect, args.tier, args.fps, args.compliance or ["none"])
    report = render_scene(
        scene,
        args.out,
        override=args.override,
        pixel_scale=args.pixel_scale,
        supersample=args.supersample,
        root=root,
    )
    print(f"已写出 {args.out}  合规 {report['summary']}")
    return 0


def cmd_render_scene(args) -> int:
    report = render_scene_file(
        args.scene,
        args.out,
        override=args.override,
        pixel_scale=args.pixel_scale,
        supersample=args.supersample,
    )
    print(f"已写出 {args.out}  合规 {report['summary']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="reel-system Python + Pillow 参考渲染适配器")
    sub = parser.add_subparsers(dest="command", required=True)

    list_cmd = sub.add_parser("list", help="列出主题、组件、图标和合规包")
    list_cmd.set_defaults(func=cmd_list)

    still = sub.add_parser("still", help="渲染一张静帧")
    _add_common(still)
    still.add_argument("--component", required=True)
    still.add_argument("--case", default="default")
    still.add_argument("--params", type=Path, help="参数 JSON，提供时忽略 --case")
    still.add_argument("--tier", default="standard", choices=["short", "standard", "long"])
    still.add_argument("--at", type=float, default=1.0, help="0 到 1，静帧在成片中的位置")
    still.add_argument("--out", required=True)
    still.set_defaults(func=cmd_still)

    render = sub.add_parser("render", help="把一个组件渲染成独立 B-roll 包")
    _add_common(render)
    render.add_argument("--component", required=True)
    render.add_argument("--case", default="default")
    render.add_argument("--params", type=Path)
    render.add_argument("--tier", default="standard", choices=["short", "standard", "long"])
    render.add_argument("--fps", type=int, default=30, choices=[24, 25, 30])
    render.add_argument("--out", required=True, help="输出目录")
    render.set_defaults(func=cmd_render)

    scene = sub.add_parser("render-scene", help="按场景 JSON 渲染 B-roll 或透明叠加")
    scene.add_argument("--scene", required=True, type=Path)
    scene.add_argument("--out", required=True)
    scene.add_argument("--override", type=Path)
    scene.add_argument("--pixel-scale", type=float, default=1.0)
    scene.add_argument("--supersample", type=int, default=2)
    _add_font_dir(scene)
    scene.set_defaults(func=cmd_render_scene)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    font_dir = getattr(args, "font_dir", None)
    if font_dir is not None:
        os.environ["REEL_FONT_DIR"] = str(font_dir)
    try:
        return args.func(args)
    except RenderError as exc:
        print(f"错误：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
