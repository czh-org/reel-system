# Python Pillow 参考适配器

[返回适配器说明](../README.md)

这是 Python 参考渲染 Adapter（适配器）。它用 Python、Pillow、NumPy 和本机 FFmpeg 读取仓库里的主题、组件、场景、受控图标和合规包，画出静帧或短视频。契约仍以 [interface.md](../interface.md) 为准，Pillow 和 FFmpeg 的参数不写进主题或场景。

## 安装

```bash
python3 -m pip install -r adapters/python-pillow/requirements.txt
```

还需要本机的 `ffmpeg`（含 libx264；透明叠加还需要 libvpx-vp9）。中文用 MiSans 的五档静态文件（Regular / Medium / Semibold / Bold / Heavy），英文和数字用 Geist 可变字体 `Geist-VariableFont_wght.ttf`，由 Pillow 的 `wght` 轴取 400 到 800。把这些文件放在一个目录里，再设置：

```bash
export REEL_FONT_DIR=/path/to/fonts
```

不设置时依次查找仓库内 `fonts/`、`~/.local/share/fonts/custom` 和 `~/.local/share/fonts`。`still`、`render`、`render-scene` 也可以传 `--font-dir`，它优先于环境变量。仍可用 `REEL_FONT_CJK`、`REEL_FONT_LATIN` 指向单个文件或家族名。找不到时中文回退到 Noto Sans CJK SC，拉丁字母回退到 Inter，然后是 DejaVu Sans。字体二进制不要提交进公开仓库。

## 命令

在仓库根目录运行：

```bash
python3 adapters/python-pillow/cli.py list
python3 adapters/python-pillow/cli.py still --component curve-compare --theme editorial-light --aspect 9:16 --out /tmp/curve.webp
python3 adapters/python-pillow/cli.py render --component bar-compare --case multiplier --theme dark-tech --aspect 16:9 --out /tmp/bars
python3 adapters/python-pillow/cli.py render-scene --scene examples/scenes/standalone-broll.sample.json --out /tmp/broll
```

`still` 出一张静帧。`render` 把一个组件收成独立 B-roll 目录：`video.mp4`、`guide.json`、`scene.resolved.json`、`compliance-report.json`。`render-scene` 按场景的 `mode` 选择：`broll` 出上面这套，`srt-package` 出带透明通道的 `overlay.webm`、`guide.json` 和合规报告。视频不入库。

教学主题在 `examples/themes/`，不进入生产目录。要试账号覆盖，请写 `--theme editorial-light --override examples/themes/account-override.sample.json`。`--override` 也可以再叠一份本地 JSON。本地 `overrides/themes/` 与 `overrides/compliance/` 若存在，会盖过同名公开文件。

时长只有 `short` / `standard` / `long`（3 / 6 / 10 秒）。画幅是 `9:16`、`16:9`、`1:1`、`4:5`。画面按 2 倍超采样后缩回。缓动只用 `linear`（smooth）、`easeOutCubic`（eout）、`easeInOutCubic`（eio）、`easeOutBack`（eback）。

## 标准样片

```bash
python3 adapters/python-pillow/generate_golden.py
```

会重写 [golden/](../../golden/README.md) 里的两张拼版。冒烟：

```bash
python3 adapters/python-pillow/smoke_test.py
```

它渲染全部组件和昼夜节律母题在 `editorial-light` 与 `dark-tech` 下的关键帧、一段 1 秒视频、合规审计和图标，结果只留在临时目录。
