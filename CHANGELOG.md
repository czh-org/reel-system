# 更新日志

本文件遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)（更新日志格式），版本号遵循 SemVer（语义化版本）。仓库版本以根目录 [VERSION](VERSION) 为准。

分类使用：新增、变更、弃用、移除、修复、安全。小节标题带上版本号，避免文档内锚点重复。

## [0.2.1] - 2026-12-12

当前准备发布。

### 0.2.1 新增

- 根目录 `VERSION` 作为唯一仓库版本。参考适配器写出的 `guide.json`、`scene.resolved.json` 和合规报告改从这里取值。
- 校验确认 `examples/themes` 不会进入生产主题目录。
- `ROADMAP.md` 写下细粒度 SemVer 路线，以及 Spec（规范提案）、Ticket（议题）、Release（发布）三层治理。
- `specs/PRINCIPLES.md` 写下十条 Step-Back（退后一步）准则和卡点触发速查表。

### 0.2.1 变更

- 更新日志改为 Keep a Changelog。校验读取 `VERSION`，并核对本文有对应的 `## [版本]` 条目。
- 示例主题只留在 `examples/themes/`。生产主题目录不再扫描它；试用时用 `--override` 显式传入。

### 0.2.1 移除

- 主题、组件、场景、合规包和图标清单里重复抄写的仓库版本号。对应 JSON Schema（JSON 结构约束）不再声明该字段。

## [0.2.0] - 2026-12-12

### 0.2.0 新增

- 增加可运行的参考渲染 Adapter（适配器）`adapters/python-pillow`。它用 Python、Pillow、NumPy 和 FFmpeg 读取主题、组件、场景、图标和合规包。
- 实作昼夜节律母题 `circadian-arc` 的静帧和动画：地平线弧线、太阳到月亮、时段胶囊。
- 受控图标从 7 个扩展到 30 个，覆盖通用讲解、数据趋势和科普机制。
- 增加双主题标准样片 `golden/`，可用 `generate_golden.py` 重新生成。
- 校验覆盖标准样片、图标数量和参考适配器路径。GitHub 工作流在结构校验后运行短冒烟，仍使用免费的 `ubuntu-latest`。

### 0.2.0 变更

- 锁死 1080 基准下的字号阶梯：`heroNum` 104、`title` 64、`cardTitle` 68、`subtitle` 38、`label` 34、`body` 32、`caption` 24，最小字号 24。卡片主标题使用 `cardTitle`，不再用副标题字号代替。中文映射 MiSans 五档，拉丁字母使用 Geist 可变字体的 `wght` 轴。
- 主题增加 8px 间距阶梯 `spacing`：8、16、24、32、48、64。卡片按内容取高，整组在安全区垂直居中，组内留白小于组间间距。
- 画面主标题保持纯文字。标题下方只留栅格空隙，不画主色短杠。
- 参考适配器提高画面密度：卡片投影、更粗的图形，以及机制示意里的双层粒、屏障对照、结构外壳和显微光圈。标准样片用上述字体重新生成。

## [0.1.0] - 2026-12-12

### 0.1.0 新增

- 建立视频视觉设计系统 v0.1 底层：画面规范、给 Agent 的入口、编导验收清单。
- 增加主题、场景、组件、图标清单和合规包的 JSON Schema。
- 增加浅色编辑感与深色技术两套 Design Token（设计令牌），深色主题继承浅色主题。
- 增加六个组件和一个母题样板 `circadian-arc`，以及受控线标图标。
- 增加渲染器无关的 Adapter 契约，覆盖独立 B-roll 与按字幕轴包装的整片。
- 增加只依赖 Python 3 标准库的校验入口，并在 GitHub 官方 `ubuntu-latest` 上运行。
- 用 `.gitignore` 与 Git LFS（Git 大文件存储）规则隔离私有覆盖层、密钥和视频成片。
