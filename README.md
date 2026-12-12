# reel-system

**语言：** [English](README.en.md)

reel-system v0.2 是一套模块化、可演进的视频视觉设计系统（Video Design System）。它把讲解类画面的颜色、字体、分镜、图标和合规规则从具体渲染器里拆出来，让同一套设计可以接到不同的出片程序上，而不会在换引擎时把视觉规矩丢掉。v0.2 附带一个可运行的 Python 参考适配器，以及浅色、深色两张标准样片。

本仓库是公开库。这里没有特定公司、内部产品、私人信息或密钥。真实品牌色和内部词表只放在本地的 `overrides/`，该目录已被忽略。

## 分层

视觉怎么做，写在 `specs/`。文件长什么样，由 JSON Schema（JSON 结构约束）锁住，放在 `schemas/`。可替换的颜色、字体和节奏是 Design Token（设计令牌），放在 `themes/`。画面零件在 `components/`，可复用的场景气质在 `components/motifs/`。线条图标在 `assets/icons/`。可插拔词表在 `compliance/`。渲染器通过 Adapter（适配器）读取这些文件，契约在 `adapters/`。

版本号遵循 SemVer（语义化版本），只写在根目录 `VERSION`，当前是 v0.2.1。协作通过 PR（拉取请求）进行。标准样片是小于 256 KiB 的 WebP。若将来确需入库较大的预览图，走 Git LFS（Git 大文件存储）；`.mp4`、`.mov`、`.webm` 等成片不入库。

## 30 秒核对

```bash
python3 checks/run_all.py
```

通过时退出码为 0。参考适配器还可以跑：

```bash
python3 adapters/python-pillow/smoke_test.py
```

GitHub 上的工作流先跑结构校验，再跑这条短冒烟，使用官方免费的 `ubuntu-latest`。完整成片由外部机器人或本地按需执行。标准样片见 [golden/](golden/README.md)，参考适配器见 [adapters/python-pillow](adapters/python-pillow/README.md)。

## 从哪里读起

- 全库地图：[INDEX.md](INDEX.md)
- 画面规范：[specs/DESIGN.md](specs/DESIGN.md)
- 给 AI / 多模型的唯一入口：[specs/AGENTS.md](specs/AGENTS.md)
- 编导验收：[specs/REVIEW_CHECKLIST.md](specs/REVIEW_CHECKLIST.md)
- 怎么参与：[CONTRIBUTING.md](CONTRIBUTING.md)

## 许可

[MIT](LICENSE)。许可正文使用通行英文，以便代码托管平台识别。
