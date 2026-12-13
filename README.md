# reel-system

**语言：** [English](README.en.md)

reel-system 是一套讲解类视频的视觉设计系统（Video Design System）。它把讲解画面的颜色、字体、分镜、图标和合规规则放在与渲染器无关的文件里，渲染器按统一的契约读取这些文件。换渲染器时，这些规则不用重写。当前版本是 `v0.2.2`，带一个可运行的 Python 参考适配器和浅色、深色两张标准样片。

本仓库是公开库，不含特定公司、内部产品、私人信息或密钥。真实品牌色和内部词表只放在本地 `overrides/`，该目录已被 Git 忽略。

## 目录结构

| 路径 | 内容 |
| --- | --- |
| `specs/` | 画面规范和验收清单 |
| `schemas/` | JSON Schema（JSON 结构约束），规定各类文件的结构 |
| `themes/` | Design Token（设计令牌），即可替换的颜色、字体和节奏 |
| `components/` | 画面零件 |
| `components/motifs/` | 可复用的场景母题 |
| `assets/icons/` | 线条图标 |
| `compliance/` | 可插拔的合规词表 |
| `adapters/` | Adapter（适配器）契约，渲染器按它读取以上文件 |

版本号遵循 SemVer（语义化版本），只写在根目录 `VERSION`，当前是 `v0.2.2`。改动通过 PR（拉取请求）合入。标准样片是小于 256 KiB 的 WebP。以后如果需要入库较大的预览图，使用 Git LFS（Git 大文件存储）；`.mp4`、`.mov`、`.webm` 等成片不入库。

## 校验

```bash
python3 checks/run_all.py
```

通过时退出码为 0。参考适配器另有冒烟测试：

```bash
python3 adapters/python-pillow/smoke_test.py
```

GitHub Actions 在 `ubuntu-latest` 上先运行结构校验，再运行冒烟测试。完整成片不在 CI 中渲染，由本地或外部程序按需生成。标准样片见 [golden/](golden/README.md)，参考适配器的用法见 [adapters/python-pillow](adapters/python-pillow/README.md)。

## 从哪里读起

- 全库地图：[INDEX.md](INDEX.md)
- 画面规范：[specs/DESIGN.md](specs/DESIGN.md)
- 给 AI 和多模型的入口：[specs/AGENTS.md](specs/AGENTS.md)
- 编导验收：[specs/REVIEW_CHECKLIST.md](specs/REVIEW_CHECKLIST.md)
- 参与方式：[CONTRIBUTING.md](CONTRIBUTING.md)

## 许可

[MIT](LICENSE)
