# 路线图

[返回总索引](INDEX.md)

版本号遵循 SemVer（语义化版本），只写在根目录 [VERSION](VERSION)。发布按小步走：一个版本只做一件已经说清的事。仓库版本当前是 `v0.3.0`。

`v0.2.0` 的带注释 Git Tag（版本标签）和 GitHub Release（发布说明）已经打在默认分支上。`v0.2.1` 的治理改动也已经进入默认分支。`v0.2.2` 已有 Git Tag。

当前仓库版本是 `v0.3.0`，已进入默认分支，尚未打 Git Tag 和 GitHub Release。`v0.3.0` 实际交付的是 `vox-sand-light` 主题、`html-svg-chrome` 适配器、`vox-sand-light` 标准拼版，以及改为 AGPL-3.0 的许可证，详见 [CHANGELOG.md](CHANGELOG.md)。下面 `v0.2.3` 和 `v0.3.0` 两节列出的计划项尚未完成，保留原样，版本号待后续排期时再定。

## 版本一览

| 版本 | 做什么 |
| --- | --- |
| `v0.2.1` | 补齐 `v0.2.0` 的标签与发布说明，清掉 W1 / W2 / W3 / W7，落地本文件、准则和三层治理 |
| `v0.2.2` | 核心护栏与视觉层级 |
| `v0.2.3` | 结构瘦身 |
| `v0.3.0`（当前） | 已交付 `vox-sand-light` 主题、`html-svg-chrome` 适配器和 AGPL-3.0 许可证。原计划的破坏性令牌契约升级尚未完成 |
| `v0.3.1`–`v0.3.7` | 排版、图表、图标导入、第二渲染器、视觉回归和两个限时试验 |
| `v0.4.0-alpha.1` | Alpha Test（内部端到端压测） |
| `v0.5.0-beta.1` | Beta Test（对外一致性与协作者试运行） |

## v0.2.1

这一版已经进入默认分支。

- 确认 `v0.2.0` 的 Git Tag 与 GitHub Release 已经存在，不重复发布。
- W1：去掉本机环境路径，并留下防回长检查。
- W2：仓库版本只保留根目录 `VERSION`。
- W3：`CHANGELOG.md` 使用 Keep a Changelog（更新日志格式），并与 `VERSION` 对照。
- W7：`examples/themes` 与生产主题目录隔离。
- 落地本路线图、[specs/PRINCIPLES.md](specs/PRINCIPLES.md)，以及下面的三层治理。

## v0.2.2

核心护栏与视觉层级。这一版改画面，已经进入默认分支。

- W10：`title` 68px，大于 `cardTitle` 56px。
- W8：禁止把字号静默缩到 `min_size` 以下。
- W9：用 AST（抽象语法树）禁止 `px()` 魔数。
- W12：`generate_golden.py` 对字体做严格断言。
- W4、W11、W13 与上面的护栏同一批验收。开 Ticket（议题）时写清各自的验收标准，不在本路线图里临时补定义。

## v0.2.3

结构瘦身。

- 拆分 `checks/run_all.py`。
- `themes/dark-tech.json` 去掉冗余字段。

## v0.3.0

已交付 `vox-sand-light` 主题、`html-svg-chrome` 适配器和 AGPL-3.0 许可证。

原计划的破坏性令牌契约升级尚未完成：

- 吸收 IBM Design Language 的 `2x Grid for Video`（面向视频的 2 倍栅格）与动效法则。
- 合并 `spacing` 与 `space`。
- 图标补充 `source` 与 `license` 元数据。
- 映射到 DTCG 2025.10（Design Tokens Community Group，设计令牌社区组规范）。

## v0.3.1

W3C CLReq（中文排版需求）的纯函数中文排版层。只做可单测的排版函数，不绑死某一个渲染器。

## v0.3.2

FT Visual Vocabulary（金融时报视觉词汇表）的图表选型规范。先规定什么数据用什么图，再谈新组件。

## v0.3.3

Iconify 导入脚本。导入结果仍要落到受控图标清单，不在组件里内嵌临时 SVG。

## v0.3.4

第二渲染器的最小切片：只做组件 `checklist-cards`，并把 Design Token（设计令牌）映射为 CSS 变量（层叠样式表变量）。

## v0.3.5

Playwright 视觉回归质检。比较的是这一版允许改变的画面，不把未验收的像素差放进默认分支。

## v0.3.6

Vega-Lite 限时 spike（时间盒试验）。到期要么收成规范，要么删掉试验代码。

## v0.3.7

Three.js 与 Kenney CC0 素材的限时 spike。同样到期收口或删除。

## v0.4.0-alpha.1

Alpha Test。用连续 10 条真实讲解视频做端到端闭环压测：从主题、场景、图标、合规到参考适配器出片。不过关就不进入 Beta。

## v0.5.0-beta.1

Beta Test。两件事都要成立：两个适配器画出的结果一致；外部协作者不看额外指导，也能按仓库里的文档提交 PR（拉取请求）。

## 三层治理

日常开发只走这三层。能用现有校验挡住的事，不必先写长文。

### Spec（规范提案）

文件放在 `specs/proposals/NNN-*.md`，全文不超过 40 行。只在下面三种情况写：

- 要改契约，例如 JSON Schema、适配器输入输出或 Design Token 的含义
- 要引入新的依赖
- 改动跨过 3 个以上目录

其余改动直接进 Ticket，不另起提案。

### Ticket（议题）

用 GitHub Issue。1 个 Ticket 对应 1 个 PR，单个 PR 不超过 200 行。拔草必须在同一个 PR 里留下一条防回长检查，避免同一处再长回来。同时进行的 Ticket 不超过 2 个。日常 PR 使用 squash merge（压缩合并）。

`v0.2.1` 用来把这套规则写进仓库，因此落地治理的这一次改动可以超过 200 行。从下一个 Ticket 起按这个上限执行。

### Release（发布）

每积累 3 到 8 个已验收 Ticket，再批量发布一次：切带注释的 Git Tag，写 GitHub Release，并更新 Keep a Changelog。不要每个 Ticket 都发一版。
