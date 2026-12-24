# 总索引

[简体中文说明](README.md) · [English](README.en.md)

这是仓库的结构化地图。链接由 `python3 checks/run_all.py` 检查，断了就会失败。术语第一次出现在 [根说明](README.md) 里已有中文对照：Design Token（设计令牌）、JSON Schema（JSON 结构约束）、Git LFS（Git 大文件存储）、SemVer（语义化版本）、Adapter（适配器）、PR（拉取请求）。

## 目录树

```text
.
├── README.md / README.en.md
├── INDEX.md
├── VERSION
├── CHANGELOG.md
├── ROADMAP.md
├── CONTRIBUTING.md
├── LICENSE
├── NOTICE
├── SECURITY.md
├── AGENTS.md
├── specs/
│   ├── DESIGN.md
│   ├── AGENTS.md
│   ├── PRINCIPLES.md
│   └── REVIEW_CHECKLIST.md
├── schemas/
│   ├── theme.schema.json
│   ├── scene.schema.json
│   ├── component.schema.json
│   ├── icon-manifest.schema.json
│   └── compliance.schema.json
├── themes/
│   ├── editorial-light.json
│   ├── dark-tech.json
│   └── vox-sand-light.json
├── components/
│   ├── curve-compare/
│   ├── bar-compare/
│   ├── particle-ratio/
│   ├── iso-queue/
│   ├── mechanisms/
│   ├── checklist-cards/
│   └── motifs/circadian-arc/
├── assets/icons/
├── compliance/
│   ├── none.json
│   └── example-general-cn.json
├── adapters/
│   ├── python-pillow/
│   └── html-svg-chrome/
├── golden/
├── checks/run_all.py
├── examples/
└── .github/
```

## 入口

| 文件 | 作用 |
| --- | --- |
| [README.md](README.md) | 简体中文首页 |
| [README.en.md](README.en.md) | 完整英文版 |
| [AGENTS.md](AGENTS.md) | 指向 Agent 唯一入口的短指针 |
| [VERSION](VERSION) | 仓库版本。SemVer 单行文本，是唯一副本 |
| [CHANGELOG.md](CHANGELOG.md) | Keep a Changelog 更新日志，条目必须覆盖 `VERSION` |
| [ROADMAP.md](ROADMAP.md) | 细粒度 SemVer 路线，以及 Spec（规范提案）、Ticket（议题）、Release（发布）三层治理 |
| [CONTRIBUTING.md](CONTRIBUTING.md) | 协作、审 PR、加模块 |
| [SECURITY.md](SECURITY.md) | 如何私下报告漏洞 |
| [LICENSE](LICENSE) | AGPL-3.0 许可证正文 |
| [NOTICE](NOTICE) | 版权署名 `Copyright (c) 2026 Eric Chu`，以及商业双授权说明 |

## 规范

| 文件 | 作用 |
| --- | --- |
| [specs/DESIGN.md](specs/DESIGN.md) | 浅色编辑感解释型动效、色彩角色、字号阶梯、画幅、时长、密度 |
| [Never-list](specs/DESIGN.md#never-list绝不做的事) | 绝不做的事 |
| [specs/AGENTS.md](specs/AGENTS.md) | 给任意模型的精简入口 |
| [specs/PRINCIPLES.md](specs/PRINCIPLES.md) | 十条 Step-Back 准则和卡点触发速查表 |
| [specs/REVIEW_CHECKLIST.md](specs/REVIEW_CHECKLIST.md) | 编导和设计师的看片清单 |

## 结构约束

说明见 [schemas/README.md](schemas/README.md)。

| Schema | 管什么 |
| --- | --- |
| [theme.schema.json](schemas/theme.schema.json) | 主题与 `extends` 继承 |
| [scene.schema.json](schemas/scene.schema.json) | 独立 B-roll 与按字幕轴包装的整片 |
| [component.schema.json](schemas/component.schema.json) | 组件 / 母题参数锁 |
| [icon-manifest.schema.json](schemas/icon-manifest.schema.json) | 图标清单 |
| [compliance.schema.json](schemas/compliance.schema.json) | 合规规则包 |

## 主题

说明见 [themes/README.md](themes/README.md)。

| id | 文件 | 说明 |
| --- | --- | --- |
| `editorial-light` | [editorial-light.json](themes/editorial-light.json) | 浅色编辑感，完整根主题 |
| `dark-tech` | [dark-tech.json](themes/dark-tech.json) | 深色技术，继承浅色主题 |
| `vox-sand-light` | [vox-sand-light.json](themes/vox-sand-light.json) | 暖沙编辑浅色，基于 Radix Colors 浅色标尺的独立根主题 |

私有覆盖的教学示例，不在生产目录：[account-override.sample.json](examples/themes/account-override.sample.json)。

## 组件

说明见 [components/README.md](components/README.md)。

| id | 说明 |
| --- | --- |
| [curve-compare](components/curve-compare/README.md) | 双曲线对比 |
| [bar-compare](components/bar-compare/README.md) | 倍数柱或堆叠柱 |
| [particle-ratio](components/particle-ratio/README.md) | 粒子占比 |
| [iso-queue](components/iso-queue/README.md) | 等轴排队 |
| [mechanisms](components/mechanisms/README.md) | 五种抽象机制 |
| [checklist-cards](components/checklist-cards/README.md) | 步骤清单 |

## 母题

说明见 [components/motifs/README.md](components/motifs/README.md)。

| id | 说明 |
| --- | --- |
| [circadian-arc](components/motifs/circadian-arc/README.md) | 从早到晚的昼夜节律弧线 |

## 图标

说明见 [assets/icons/README.md](assets/icons/README.md)，清单见 [manifest.json](assets/icons/manifest.json)。

清单登记 30 个。原先的 `sun`、`moon`、`clock`、`shield`、`pulse`、`layers`、`check` 仍在，并增加了趋势、状态和科普机制用的线标。完整表见图标说明。

## 合规

说明见 [compliance/README.md](compliance/README.md)。

| id | 文件 |
| --- | --- |
| `none` | [none.json](compliance/none.json) |
| `example-general-cn` | [example-general-cn.json](compliance/example-general-cn.json) |

## 适配层

| 文件 | 作用 |
| --- | --- |
| [adapters/README.md](adapters/README.md) | 如何接到 Python、HTML/Web 或 React |
| [adapters/interface.md](adapters/interface.md) | 输入、B-roll 包、透明叠加和剪辑对照表 |
| [adapters/html-svg-chrome/README.md](adapters/html-svg-chrome/README.md) | HTML / SVG + 无头 Chrome 适配器 |
| [adapters/python-pillow/README.md](adapters/python-pillow/README.md) | Python + Pillow 参考渲染适配器 |

## 示例

说明见 [examples/README.md](examples/README.md)。

| 文件 | 模式 |
| --- | --- |
| [standalone-broll.sample.json](examples/scenes/standalone-broll.sample.json) | 独立 B-roll |
| [bar-compare.sample.json](examples/scenes/bar-compare.sample.json) | 独立 B-roll，深色主题 |
| [srt-package.sample.json](examples/scenes/srt-package.sample.json) | 按字幕时间轴包装 |

## 标准样片

说明见 [golden/README.md](golden/README.md)。前两张由 `python-pillow` 生成，`vox-sand-light` 由 `html-svg-chrome` 生成。单文件小于 256 KiB。

| 文件 | 主题 |
| --- | --- |
| [editorial-light-contact-sheet.webp](golden/editorial-light-contact-sheet.webp) | 浅色编辑感，`9:16` 拼版 |
| [dark-tech-contact-sheet.webp](golden/dark-tech-contact-sheet.webp) | 深色技术，同一组画面 |
| [vox-sand-light-contact-sheet.webp](golden/vox-sand-light-contact-sheet.webp) | 暖沙编辑浅色，四格 9:16 拼版 |

## 校验与协作

| 文件 | 作用 |
| --- | --- |
| [checks/README.md](checks/README.md) | 校验说明 |
| [checks/run_all.py](checks/run_all.py) | 统一入口 |
| [.github/workflows/ci.yml](.github/workflows/ci.yml) | 免费 `ubuntu-latest` 工作流 |
| [.github/PULL_REQUEST_TEMPLATE.md](.github/PULL_REQUEST_TEMPLATE.md) | PR 模板 |
| [新增主题](.github/ISSUE_TEMPLATE/new-theme.md) | 议题模板 |
| [新增组件或母题](.github/ISSUE_TEMPLATE/new-component.md) | 议题模板 |
| [.gitignore](.gitignore) | 忽略私有覆盖、密钥和成片 |
| [.gitattributes](.gitattributes) | Git LFS 规则 |
