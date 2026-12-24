# 更新日志

本文件遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)（更新日志格式），版本号遵循 SemVer（语义化版本）。仓库版本以根目录 [VERSION](VERSION) 为准。

分类使用：新增、变更、弃用、移除、修复、安全。小节标题带上版本号，避免文档内锚点重复。

## [0.3.0] - 2026-12-24

### 0.3.0 新增

- 公开主题 `vox-sand-light`（`themes/vox-sand-light.json`）：基于 Radix Colors 浅色标尺，暖奶白底、沙灰层级、暖橙主色，字号与安全区对齐既有 Schema。
- HTML / SVG + 无头 Chrome 适配器（`adapters/html-svg-chrome/`）：将主题角色注入为 CSS 变量，仅使用白名单缓动，合规校验读取 `compliance/` 示例包或 `none`，附 `smoke_test.mjs` 与中文说明。
- 脱敏标准拼版 `golden/vox-sand-light-contact-sheet.webp`，展示曲线、昼夜过渡、开关机制与双线对比四格 9:16 画面。

### 0.3.0 变更

- 许可证由 MIT 改为 [AGPL-3.0](LICENSE)，并提供商业双授权（Dual Licensing，即开源协议之外可另行购买商业授权）。新增根目录 [NOTICE](NOTICE)，版权署名为 `Copyright (c) 2026 Eric Chu`。`v0.2.2` 及更早版本仍按原 MIT License 授权。
- `specs/DESIGN.md` 补充浅色画布结论条配色与深浅底色平滑过渡两条通用原则。
- `checks/run_all.py` 将 `.js`、`.mjs`、`.css`、`.html` 纳入文本与路径卫生扫描，并校验 `vox-sand-light` 拼版与适配器中文文档。
- 把 `README.md`、`README.en.md`、`ROADMAP.md`、`INDEX.md` 和各目录说明中的当前版本、主题、适配器和标准样片描述同步到 `v0.3.0`。
- `checks/run_all.py` 新增当前版本一致性检查：`README.md` 和 `README.en.md` 写明的当前版本必须与 `VERSION` 一致。

## [0.2.2] - 2026-12-12

### 0.2.2 新增

- 增加字号单调性检查。生产主题必须满足 `hero` 120 > `title` 68 > `cardTitle` 56 > `section` 48 > `body` 42 > `caption` 30 > `micro` 24，最小字号仍不少于 24。出现倒挂或相等时，校验指出主题文件和对应层级。
- 用 AST（抽象语法树）扫描 `renderers/`。`px()` 的参数里不再允许数字字面量。
- 核对 `REGISTRY` 与组件目录、组件 Schema 的 id。不一致时列出差异。
- 在生成标准样片时核对实际加载的字体是 MiSans 与 Geist。落到 Noto、DejaVu 或其他回退字体时直接失败。结构校验不要求本机安装这两套字体。

### 0.2.2 变更

- 把 `title` 从 64px 调到 68px Bold，把 `cardTitle` 从 68px 调到 56px Bold。同时拉开 `subtitle`、`label`、`body` 和 `caption`，避免出现新的倒挂。
- 让超宽文字先按可用宽度换行。拆不开的片段最多收到主题 `minSizePx`。仍然放不下就抛出 `RenderError`，不再静默画出小于最小字号的字。
- 把渲染器里的间距和描边改为 spacing 阶梯，或落在 4px 半步上的命名常量。
- 把主题合并、表情判断和 `uniqueField` 去重收成一份，放在 `core/kit.py`。
- 去掉适配器入口里手写的 `sys.path`。按新字号和栅格重新生成标准样片。

### 0.2.2 修复

- 修正画面主标题小于卡片标题的层级倒挂。
- 去掉卡片底部的实心色条。半透明填充按 alpha 合成到已有画面上，不再画成不透明色。
- 胶囊标签按真实字宽留白，左右至少一档大间距，文字只画一次。

## [0.2.1] - 2026-12-12

### 0.2.1 新增

- 根目录 `VERSION` 作为唯一的仓库版本。参考适配器写出的 `guide.json`、`scene.resolved.json` 和合规报告从这里读取版本号。
- 校验会确认 `examples/themes` 不在生产主题目录中。
- 本机路径扫描：`checks/run_all.py` 检查已跟踪的文本文件，发现本机绝对路径即失败。
- `ROADMAP.md`：各版本的范围，以及 Spec（规范提案）、Ticket（议题）、Release（发布）三层流程。
- `specs/PRINCIPLES.md`：十条 Step-Back（退后一步）准则和卡点触发速查表。

### 0.2.1 变更

- 字体目录改为从 `REEL_FONT_DIR` 或 `--font-dir` 读取，代码和文档中不再写本机绝对路径。
- `CHANGELOG.md` 改为 Keep a Changelog 格式。校验读取 `VERSION`，并检查本文件有对应的 `## [版本]` 条目。
- 示例主题只保留在 `examples/themes/`，生产主题目录不再扫描它。试用示例主题时用 `--override` 传入。

### 0.2.1 移除

- 主题、组件、场景、合规包和图标清单中重复的仓库版本号。对应的 JSON Schema（JSON 结构约束）不再声明该字段。

## [0.2.0] - 2026-12-12

### 0.2.0 新增

- 可运行的参考渲染适配器 `adapters/python-pillow`。它用 Python、Pillow、NumPy 和 FFmpeg 读取主题、组件、场景、图标和合规包。
- 昼夜节律母题 `circadian-arc` 的静帧和动画：地平线弧线、太阳到月亮的变化、时段胶囊。
- 受控图标从 7 个增加到 30 个，覆盖通用讲解、数据趋势和科普机制。
- 双主题标准样片 `golden/`，可用 `generate_golden.py` 重新生成。
- 校验覆盖标准样片、图标数量和参考适配器路径。GitHub Actions 在结构校验之后运行冒烟测试。

### 0.2.0 变更

- 固定 1080 宽基准下的字号阶梯：`heroNum` 104、`title` 64、`cardTitle` 68、`subtitle` 38、`label` 34、`body` 32、`caption` 24，最小字号 24。卡片主标题使用 `cardTitle`，不再用副标题字号代替。中文使用 MiSans 五档字重，拉丁字母和数字使用 Geist 可变字体的 `wght` 轴。
- 主题增加 8px 间距阶梯 `spacing`：8、16、24、32、48、64。卡片高度随内容变化，整组卡片在安全区内垂直居中，组内留白小于组间间距。
- 画面主标题只保留文字。标题下方只留栅格间距，不再画主色短杠。
- 参考适配器提高画面密度：卡片加投影，图形加粗，机制示意增加双层粒、屏障对照、结构外壳和显微光圈。标准样片用上述字体重新生成。

## [0.1.0] - 2026-12-12

### 0.1.0 新增

- 视频视觉设计系统 v0.1 的基础文件：画面规范、给 Agent 的入口、编导验收清单。
- 主题、场景、组件、图标清单和合规包的 JSON Schema。
- 浅色编辑感和深色技术两套 Design Token（设计令牌），深色主题继承浅色主题。
- 六个组件、母题样板 `circadian-arc` 和受控线标图标。
- 与渲染器无关的 Adapter 契约，覆盖独立 B-roll 和按字幕轴包装的整片。
- 只依赖 Python 3 标准库的校验入口，在 GitHub 的 `ubuntu-latest` 上运行。
- 用 `.gitignore` 和 Git LFS（Git 大文件存储）规则排除私有覆盖层、密钥和视频成片。
