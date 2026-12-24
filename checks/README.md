# 校验

[返回总索引](../INDEX.md)

入口：

```bash
python3 checks/run_all.py
```

只用 Python 3 标准库。全部通过时打印 `[PASS]` 并以退出码 0 结束；任一失败退出码为 1。

## 检查什么

| 段落 | 内容 |
| --- | --- |
| 必要文件 | v0.1 约定的入口文件都在 |
| 仓库卫生 | `.gitignore` 隔离 `overrides/`、`.env` 和视频；`.gitattributes` 写明 Git LFS（Git 大文件存储）；单文件超过 256 KiB 且不是 LFS 指针则失败；视频、字体、密钥文件名直接拒绝；扫描疑似私钥和令牌 |
| 环境路径 | 已跟踪文本文件不得出现本机环境目录、macOS 用户目录或 Linux 家目录的绝对路径。检查脚本里的正则定义整段跳过，不误伤自己 |
| JSON 语法 | 所有 JSON 可解析，且没有重复键 |
| Schema 关键字 | `schemas/` 只用校验器真正实现的 JSON Schema（JSON 结构约束）关键字 |
| 受控图标 | `viewBox`、线宽、端点、禁止脚本和外链；清单与 `svg/` 一一对应，且不少于 24 个 |
| 标准样片 | `golden/` 的三张 WebP 拼版存在、是真实图像，且小于 256 KiB |
| 参考适配器 | `adapters/python-pillow` 的核心、渲染器和命令行路径都在 |
| 栅格字面量 | 用 AST（抽象语法树）扫描 `renderers/`，`px()` 的参数里不能出现数字字面量 |
| 主题 | 结构、继承、合并后的色彩角色和时长档 |
| 示例主题隔离 | `examples/themes` 不得与 `themes/` 重名或同 id；生产目录的加载函数不得再扫描示例目录 |
| 组件与母题 | 参数锁，以及 `example.json` 覆盖每个变体 |
| 组件登记 | `REGISTRY` 与 `components/` 目录、组件 Schema 的 id 一一对应 |
| 合规规则 | 规则包结构；示例文案不得命中严重级别为错误的禁用词 |
| 场景示例 | 独立 B-roll 与字幕包装都能对上组件参数 |
| 索引链接 | 全部 Markdown 的内部链接和标题锚点，包括 `INDEX.md` |
| 文档与工作流 | 中文入口、英文版互链、根目录 `VERSION`，更新日志里必须有对应条目，`README.md` 和 `README.en.md` 写明的当前版本必须与 `VERSION` 一致；工作流只在 `ubuntu-latest` 上运行本脚本 |

GitHub 工作流见 [.github/workflows/ci.yml](../.github/workflows/ci.yml)。它先跑本脚本，再跑参考适配器的短冒烟，仍然只用免费的 `ubuntu-latest`。完整成片不放进工作流。标准样片在 [golden/](../golden/README.md)，单张必须小于 256 KiB。

图标和主题的像素好不好看，用 [验收清单](../specs/REVIEW_CHECKLIST.md)，不由本脚本打分。
