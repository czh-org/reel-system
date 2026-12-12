# 示例

[返回总索引](../INDEX.md)

示例用通用文案，用来证明 Schema 和参数锁能跑通。它们不是成片，也不是品牌。`examples/themes/` 里的主题文件不进入生产目录 `themes/`，适配器的生产主题列表也不会扫描这里。

| 文件 | 说明 |
| --- | --- |
| [scenes/standalone-broll.sample.json](scenes/standalone-broll.sample.json) | 独立 B-roll，浅色主题，竖屏双曲线 |
| [scenes/bar-compare.sample.json](scenes/bar-compare.sample.json) | 独立 B-roll，深色主题，横屏倍数柱 |
| [scenes/srt-package.sample.json](scenes/srt-package.sample.json) | 按字幕时间轴包装：昼夜弧线接步骤清单 |
| [themes/account-override.sample.json](themes/account-override.sample.json) | 只覆盖主色和强调色的继承示例 |

组件自己的合法参数在各自目录的 `example.json`。真实项目的场景不要提交回本仓库。
