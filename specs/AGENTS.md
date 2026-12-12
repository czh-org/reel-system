# 给 AI Agent 的唯一入口

[返回总索引](../INDEX.md)

任何模型（Claude、GPT、Grok、Cursor 及其他）在这个仓库里改视觉或加模块之前，先读完本文件，再按需打开下面三份，不要另找第二套规则：

1. [DESIGN.md](DESIGN.md)：画面角色、画幅、时长、缓动和 Never-list（绝不做的事）。
2. [schemas/README.md](../schemas/README.md)：JSON Schema（JSON 结构约束）管什么。
3. 与你要改的目录同级的 `README.md`。

视觉规则以 `DESIGN.md` 为准。结构以 `schemas/` 为准。本文件只规定做事顺序。三处冲突时，收紧的那条生效。

## 你在公开库里

这里是公开仓库。不要写入特定公司名、内部产品名、私人信息、密钥、令牌或内部词表。示例文案保持通用，例如“方案甲”“看趋势”。真实品牌放在本地 `overrides/`，该目录已被忽略，不要创建后提交。

## 产出契约

- 新主题是一份符合 `theme.schema.json` 的 JSON。根主题写全；账号主题用 `extends` 继承，只覆盖要改的 Design Token（设计令牌）。
- 新画面零件是一个目录：`schema.json` + `example.json` + `README.md`。参数要锁类型、个数和字数。
- 高频场景气质放在 `components/motifs/`，`kind` 为 `motif`。第一个样板是 `circadian-arc`。
- 新图标先改 `assets/icons/manifest.json`，再放入同规格 SVG。不要在组件里内嵌临时 SVG。
- 场景用 `scene.schema.json`。独立 B-roll 用 `mode: broll`；整片按字幕轴包装用 `mode: srt-package`。
- 渲染器只通过 [适配器契约](../adapters/interface.md) 接入。不要把某个引擎的私有字段写进主题或场景。

## 视觉硬规则

- 取色只用角色名：`primary`、`ink`、`neutral` 等。不写 `#` 色值。
- 时长只用 `short` / `standard` / `long`（3 / 6 / 10 秒）。
- 缓动只用 `linear`、`easeOutCubic`、`easeInOutCubic`、`easeOutBack`。
- 图标只用清单里的 id，线条规格保持 `viewBox="0 0 24 24"` 与线宽 2。
- 渲染字符串里不放表情符号。
- 一个镜头一个主角色、一个差异。

## 文档和评论

仓库里给人读的文档、索引、PR（拉取请求）说明、议题模板和代码注释使用简体中文。Design Token、JSON Schema、Git LFS（Git 大文件存储）、SemVer（语义化版本）、Adapter（适配器）、PR 这些词保留英文，并在该文第一次出现时用括号加上简短中文。

不要为了“看起来完整”去改你没被要求改的模块。

## 做完必跑

```bash
python3 checks/run_all.py
```

退出码必须是 0。不要把 `.mp4`、`.mov`、`.webm`、缓存或密钥留在工作区。校验只覆盖结构和卫生；像素验收由人看预览图，重型渲染不要塞进 GitHub 工作流。
