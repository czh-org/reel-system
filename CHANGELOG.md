# 更新日志

本文件遵循 SemVer（语义化版本）。

## [0.2.0] - 2026-12-12

### 0.2.0 新增

- 增加可运行的参考渲染 Adapter（适配器）`adapters/python-pillow`。它用 Python、Pillow、NumPy 和 FFmpeg 读取主题、组件、场景、图标和合规包。
- 实作昼夜节律母题 `circadian-arc` 的静帧和动画：地平线弧线、太阳到月亮、时段胶囊。
- 受控图标从 7 个扩展到 30 个，覆盖通用讲解、数据趋势和科普机制。
- 增加双主题标准样片 `golden/`，可用 `generate_golden.py` 重新生成。
- 校验覆盖标准样片、图标数量和参考适配器路径。GitHub 工作流在结构校验后运行短冒烟，仍使用免费的 `ubuntu-latest`。

## [0.1.0] - 2026-12-12

### 新增

- 建立视频视觉设计系统 v0.1 底层：画面规范、给 Agent 的入口、编导验收清单。
- 增加主题、场景、组件、图标清单和合规包的 JSON Schema（JSON 结构约束）。
- 增加浅色编辑感与深色技术两套 Design Token（设计令牌），深色主题继承浅色主题。
- 增加六个组件和一个母题样板 `circadian-arc`，以及受控线标图标。
- 增加渲染器无关的 Adapter（适配器）契约，覆盖独立 B-roll 与按字幕轴包装的整片。
- 增加只依赖 Python 3 标准库的校验入口，并在 GitHub 官方 `ubuntu-latest` 上运行。
- 用 `.gitignore` 与 Git LFS（Git 大文件存储）规则隔离私有覆盖层、密钥和视频成片。
