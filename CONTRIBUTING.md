# 贡献指南

[返回总索引](INDEX.md)

这个仓库同时给剪辑、编导、设计和工程看。改动通过 PR（拉取请求）进来。版本号遵循 SemVer（语义化版本），只写在根目录 `VERSION`：修文档和修校验一般是补丁；加组件是次版本；改角色名、画幅或图标线宽这类不兼容约定，升到下一个 0.x 或 1.0。主题、组件、场景、图标清单和合规包不要再抄一份仓库版本。发布时同步 [CHANGELOG.md](CHANGELOG.md) 里的对应条目。

## 治理

什么时候写 Spec（规范提案）、一个 Ticket（议题）怎么对应一个 PR、何时切 Release（发布），见 [路线图](ROADMAP.md)。遇到卡点先看 [Step-Back 准则](specs/PRINCIPLES.md)，一次只用一条。

## 任务怎么走

1. 先开议题，用模板说明是新主题、新组件还是新母题。已有议题就在下面补充，不要平行再开一个。
2. 从默认分支拉出自己的分支，一个分支只做一件事。
3. 按下面的模块规范改文件，并更新 [INDEX.md](INDEX.md) 与 [CHANGELOG.md](CHANGELOG.md)。
4. 本地运行 `python3 checks/run_all.py`，退出码为 0 再开 PR。
5. 画面有变化时，在 PR 里附上静帧或短预览。非技术同事按 [验收清单](specs/REVIEW_CHECKLIST.md) 看图，不看 diff 也能拒绝。
6. 校验通过且验收没有未处理意见后，再合并。

公开库不接受含有特定公司、内部产品、私人信息、密钥或内部词表的内容。那些放在本地 `overrides/`。

## PR 怎么审

| 谁 | 看什么 |
| --- | --- |
| 编导 / 设计 | 预览图：阅读密度、主色是否只有一个、安全区、图标线是否一致 |
| 工程 | Schema、示例参数、索引链接、没有大文件和敏感信息 |
| 任何人 | 文档是简体中文；英文专有名词第一次出现时带了简短中文 |

没有预览却改了会出像素的参数，可以要求补图后再审。只改校验或文档时，说明“本次没有画面变化”即可。

## 新增主题

读 [themes/README.md](themes/README.md)。公开主题必须通用。账号品牌用 `extends` 写在本地 `overrides/themes/`，不要开 PR 把品牌色合进来。

## 新增组件或母题

在 `components/<id>/` 或 `components/motifs/<id>/` 放齐三件套：

- `schema.json`：符合 [component.schema.json](schemas/component.schema.json)。字符串要有字数上限或枚举，数字要有上下限，数组要有个数范围。
- `example.json`：无变体时一个 `default` 用例；有变体时每个变体一条，并且 `id` 等于 `params.variant`。
- `README.md`：用口语写适合的口播和不适合的情况。

母题的 `kind` 是 `motif`，并且要复用已有图标和色彩角色。不要把临时 SVG 放进母题目录。

然后在 [components/README.md](components/README.md) 或 [motifs/README.md](components/motifs/README.md) 登记，并在总索引加一行。

## 新增图标

按 [图标说明](assets/icons/README.md) 的线宽和网格绘制，登记到清单。未登记的文件过不了校验。

## 新增合规包

公开仓库只增加真正通用、可以给所有人看的示例。行业或客户词表放在 `overrides/compliance/`。空包 `none` 必须保持没有规则。

## 不要做的事

画面底线见 [Never-list](specs/DESIGN.md#never-list绝不做的事)。另外：

- 不要提交 `overrides/`、`.env`、密钥、字体二进制或 `.mp4` / `.mov` / `.webm`。
- 不要引入需要额外安装的 Python 依赖来跑 `checks/run_all.py`。参考适配器自己的依赖写在 `adapters/python-pillow/requirements.txt`，不进校验脚本。
- 不要把完整成片渲染放进 GitHub 工作流。公开库在免费的 `ubuntu-latest` 上跑标准库校验，并跑参考适配器的短冒烟。
