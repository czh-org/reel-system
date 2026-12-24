# 主题

[返回总索引](../INDEX.md)

主题是一组 Design Token（设计令牌）：色彩角色、字体、字号、间距、描边、动效和画幅。组件只问角色名，不问色值。

| 文件 | 说明 |
| --- | --- |
| [editorial-light.json](editorial-light.json) | 浅色编辑感。完整根主题，`extends` 为 `null`。 |
| [dark-tech.json](dark-tech.json) | 深色技术。继承浅色主题，只替换色彩。 |
| [vox-sand-light.json](vox-sand-light.json) | 暖沙编辑浅色。基于 Radix Colors 浅色标尺的完整根主题。 |

色彩角色使用驼峰名，例如 `primarySoft`、`onColor`。不要写成带下划线的名字。

## 新增一个公开主题

1. 在本目录新建 `<id>.json`，`id` 与文件名一致，并指向 `../schemas/theme.schema.json`。
2. 能继承就继承。只有整套角色都不同时，才把 `extends` 设为 `null` 并写全字体、字号、画幅和缓动。
3. 画幅像素和安全区沿用根主题，不要另起一套分辨率。
4. 补上 [INDEX.md](../INDEX.md) 的一行，并跑 `python3 checks/run_all.py`。

公开主题必须通用，不能是某个客户的品牌色。

## 账号和私有品牌

真实账号色放在本地 `overrides/themes/`，不要提交。该目录已被 `.gitignore` 排除。文件仍是同一份主题结构，例如只覆盖主色和强调色：

```json
{
  "id": "my-account",
  "extends": "editorial-light",
  "name": { "zh": "我的账号", "en": "My account" },
  "description": { "zh": "只放在本机。", "en": "Local only." },
  "colors": { "primary": "#3355AA", "accent": "#CC7722" }
}
```

适配器的生产目录只读 `themes/`，再读 `overrides/themes/`（若存在）。同 id 时本地文件覆盖公开文件。`examples/themes/` 只作教学，不会被扫进生产目录。最小示例见 [examples/themes/account-override.sample.json](../examples/themes/account-override.sample.json)，里面的颜色不是品牌。要用它，请把该文件作为 `--override` 传入，而不是当成生产主题 id。

字体文件不入库。默认寻找 MiSans 与 Geist，找不到再用回退字体。目录可用环境变量 `REEL_FONT_DIR` 或命令行 `--font-dir` 指定；留空时查找仓库内 `fonts/` 和用户字体目录。单个文件仍可用 `REEL_FONT_CJK` 与 `REEL_FONT_LATIN` 覆盖，示例见仓库根目录的 `.env.example`。
