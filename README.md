# reel-system

**语言：** [English](README.en.md)

reel-system 是一套讲解类视频的视觉设计系统（Video Design System）。它把讲解画面的颜色、字体、分镜、图标和合规规则放在与渲染器无关的文件里，渲染器按统一的契约读取这些文件。换渲染器时，这些规则不用重写。当前版本是 `v0.3.0`，带三个公开主题、两个可运行的渲染适配器（Python Pillow 与 HTML / SVG + 无头 Chrome）和三张标准样片。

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

版本号遵循 SemVer（语义化版本），只写在根目录 `VERSION`，当前是 `v0.3.0`。改动通过 PR（拉取请求）合入。标准样片是小于 256 KiB 的 WebP。以后如果需要入库较大的预览图，使用 Git LFS（Git 大文件存储）；`.mp4`、`.mov`、`.webm` 等成片不入库。

## 校验

```bash
python3 checks/run_all.py
```

通过时退出码为 0。两个适配器各有冒烟测试：

```bash
python3 adapters/python-pillow/smoke_test.py
node adapters/html-svg-chrome/smoke_test.mjs
```

`html-svg-chrome` 的冒烟测试需要先在 `adapters/html-svg-chrome/` 运行 `npm install`，并在本机安装 Chrome 或 Chromium 和 FFmpeg。GitHub Actions 在 `ubuntu-latest` 上先运行结构校验，再运行 `python-pillow` 的冒烟测试。完整成片不在 CI 中渲染，由本地或外部程序按需生成。标准样片见 [golden/](golden/README.md)，适配器的用法见 [adapters/python-pillow](adapters/python-pillow/README.md) 和 [adapters/html-svg-chrome](adapters/html-svg-chrome/README.md)。

## 从哪里读起

- 全库地图：[INDEX.md](INDEX.md)
- 画面规范：[specs/DESIGN.md](specs/DESIGN.md)
- 给 AI 和多模型的入口：[specs/AGENTS.md](specs/AGENTS.md)
- 编导验收：[specs/REVIEW_CHECKLIST.md](specs/REVIEW_CHECKLIST.md)
- 参与方式：[CONTRIBUTING.md](CONTRIBUTING.md)

## 许可

Copyright (c) 2026 Eric Chu

从 `v0.3.0` 起，本仓库采用 [GNU Affero 通用公共许可证第 3 版](LICENSE)（AGPL-3.0）授权。`v0.2.2` 及更早版本仍按发布时的 MIT License 授权。

按 AGPL-3.0 使用、修改或再分发本仓库时，请保留版权声明和原作者 Eric Chu 的署名。如果你修改了本仓库，并通过网络向用户提供服务，AGPL-3.0 要求你向这些用户提供修改后的对应源码。

如果不想承担 AGPL-3.0 的义务，可以另行获取商业授权或闭源授权，请通过 GitHub 联系 [@whereseric](https://github.com/whereseric)。署名和授权说明另见 [NOTICE](NOTICE)。
