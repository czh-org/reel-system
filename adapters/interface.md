# 适配器契约

[返回适配器说明](README.md)

版本与仓库根目录 [VERSION](../VERSION) 一致。本文件定义输入和输出，不定义像素算法。

## 输入

| 名称 | 来源 | 要求 |
| --- | --- | --- |
| Theme | `themes/*.json`，再叠加本地 `overrides/themes/` | 先按 `extends` 合并，再使用 |
| Scene | 符合 `scene.schema.json` 的对象 | `broll` 或 `srt-package` |
| Icon manifest | `assets/icons/manifest.json` 及其 SVG | 场景里的 `icons` 在 v0.1 只允许这一份 |
| Compliance | `compliance/*.json`，再叠加本地 `overrides/compliance/` | 场景点名的包；未知 id 则失败 |

合并规则：对象按键递归合并，数组和标量由子主题整个替换。`extends` 只用于寻找父主题，不进入合并结果的语义。出现循环继承则失败。

## 输出 A：独立 B-roll

对应 `mode: broll`。渲染目录示例：

```text
<out>/
  video.mp4
  guide.json
  scene.resolved.json
  compliance-report.json
```

`video.mp4` 不入库。`scene.resolved.json` 保存合并后的主题 id、画幅和最终参数，方便复查。

## 输出 B：透明叠加

对应需要铺在成片上的包装，尤其是 `mode: srt-package`。渲染目录示例：

```text
<out>/
  overlay.webm
  guide.json
  compliance-report.json
```

`overlay.webm` 带透明通道。若目标剪辑软件更习惯带透明通道的 `.mov`，可以改容器，但对照表字段不变。这两种视频都不入库。

## 剪辑对照表

`guide.json` 是给人看也给剪辑软件看的时间表。时间单位是秒，与场景一致。其中的 `version` 复制根目录 `VERSION`，不要在主题或场景里再写一份。

```json
{
  "version": "0.3.0",
  "mode": "broll",
  "aspect": "9:16",
  "fps": 30,
  "duration": 6,
  "theme": "editorial-light",
  "entries": [
    {
      "id": "curve",
      "component": "curve-compare",
      "start": 0,
      "end": 6,
      "cueIndex": null,
      "note": "双曲线对比"
    }
  ]
}
```

字幕包装时，`cueIndex` 写字幕序号，`start` / `end` 与 cue 相同。不要在 `shot` 里再写一套时间。

## 合规报告

`compliance-report.json` 至少包含：用了哪些包、每条命中的规则 id、严重级别、文字片段所在的镜头 id。没有命中时，`findings` 为空数组，并标明 `pass: true`。包 id 为 `none` 时仍然写报告，说明没有执行词表。

## 失败即停止

下列情况不要“尽量渲染”：

- JSON 不符合 Schema，或组件参数超出字数和个数
- 主题继承断了或循环
- 图标 id 不在清单中
- 场景引用了未知的合规包
- 时长档位和秒数不一致

校验脚本能挡住进入仓库的例子。适配器在真正出片前应再挡一次，因为本地 `overrides/` 不在公开仓库的检查范围内。

## 参考实现

可运行实现有 [python-pillow](python-pillow/README.md) 和 [html-svg-chrome](html-svg-chrome/README.md)。其他引擎仍按本契约接入，不要把 Pillow 或 FFmpeg 的私有参数写进主题和场景。
