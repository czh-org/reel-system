# HTML / SVG + Chrome 适配器

[返回适配器说明](../README.md) · [返回总索引](../../INDEX.md)

本目录是 [适配器契约](../interface.md) 的 HTML、SVG 与无头 Chrome 实现。它把 `themes/*.json` 的色彩、字号和间距注入为 CSS 变量，用 Puppeteer 驱动系统 Chrome 逐帧渲染，再交给 FFmpeg 合成视频或静帧。

## 依赖

- Node.js 20 或以上
- 系统安装的 Chrome 或 Chromium（可通过 `REEL_CHROME_PATH` 指定路径）
- `ffmpeg`（导出 `.mp4` 或生成标准样片时需要）
- `puppeteer-core`（通过 `package.json` 安装）

安装 Node 依赖：

```bash
cd adapters/html-svg-chrome
npm install
```

## 字体准备

字体文件不提交进仓库。适配器默认读取环境变量 `REEL_FONT_DIR`（与 `python-pillow` 一致），留空时依次查找仓库根目录的 `fonts/`、`~/.local/share/fonts/custom` 与系统字体目录。

将 MiSans 五档静态字体（`MiSans-Regular.ttf` 至 `MiSans-Heavy.ttf`）和 `Geist-VariableFont_wght.ttf` 放入目录后，执行：

```bash
export REEL_FONT_DIR=/path/to/fonts
```

未配置品牌字体时，页面会按主题声明回退到 Noto Sans CJK SC、Source Han Sans SC、Inter 或 DejaVu Sans。

## 运行命令

渲染静帧（不调用 FFmpeg）：

```bash
node adapters/html-svg-chrome/render.mjs <input.html> <out-dir> --duration 3 --theme vox-sand-light --compliance example-general-cn --stills 0,1.5
```

渲染完整视频：

```bash
node adapters/html-svg-chrome/render.mjs <input.html> <out-dir> --duration 6 --theme vox-sand-light --compliance none
```

输出目录会写入 `guide.json`、`compliance-report.json`、`scene.resolved.json`，以及静帧或 `video.mp4`。合规规则默认读取仓库内的 `compliance/none.json` 或 `compliance/example-general-cn.json`；项目私有词表请放在本地 `overrides/compliance/`。

## 冒烟测试与标准样片

运行冒烟测试（输出到系统临时目录并自动清理）：

```bash
node adapters/html-svg-chrome/smoke_test.mjs
```

重新生成 `vox-sand-light` 标准样片：

```bash
node adapters/html-svg-chrome/generate_golden.mjs
```
