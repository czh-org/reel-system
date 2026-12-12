# 组件

[返回总索引](../INDEX.md)

每个组件是一个目录，三件套缺一不可：

| 文件 | 作用 |
| --- | --- |
| `schema.json` | 锁参数类型、必填、字数和个数 |
| `example.json` | 至少一组能通过校验的参数；有变体时每种变体各一组 |
| `README.md` | 写给剪辑和编导：适合什么口播、不适合什么 |

组件不知道自己会被 Python、网页还是 React 画出来。排版差异由 [适配器](../adapters/README.md) 处理。颜色只写角色名。

| 目录 | 画面 |
| --- | --- |
| [curve-compare](curve-compare/README.md) | 双曲线，比峰值和面积 |
| [bar-compare](bar-compare/README.md) | 倍数柱或堆叠柱 |
| [particle-ratio](particle-ratio/README.md) | 粒子占比从 A 到 B |
| [iso-queue](iso-queue/README.md) | 等轴两层排队 |
| [mechanisms](mechanisms/README.md) | 五种抽象机制 |
| [checklist-cards](checklist-cards/README.md) | 两到四张步骤卡 |
| [motifs/](motifs/README.md) | 高频场景母题，不是信息图零件 |

新增步骤见 [贡献指南](../CONTRIBUTING.md)。
