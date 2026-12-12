# 受控图标

[返回总索引](../../INDEX.md)

图标是受控零件，不是随手下的装饰。清单在 [manifest.json](manifest.json)，原文件在 `svg/`。v0.1 的示例均为本仓库原创、随仓库使用 MIT 许可的极简线标，用来让校验真正跑通。

## 线条规格

每一张 SVG 的根节点必须同时满足：

- `viewBox="0 0 24 24"`
- `fill="none"`
- `stroke="currentColor"`
- `stroke-width="2"`
- `stroke-linecap="round"`
- `stroke-linejoin="round"`

不要在子节点上改线宽或改成实心。不要加 `<script>`、外链、事件属性、`style` 或嵌入对象。颜色由调用方把 `currentColor` 指到主题角色上。

## 语义映射

清单里的 `labels.zh` 与 `labels.en` 是中英文说法，给剪辑和脚本检索用。组件参数写的是 `id`，不是中文名。

| id | 中文 | 英文 | 分类 |
| --- | --- | --- | --- |
| `sun` | 太阳、白天、日出 | sun, day | time |
| `moon` | 月亮、夜晚 | moon, night | time |
| `clock` | 时钟、时长 | clock, duration | time |
| `shield` | 防护、屏障 | shield, barrier | object |
| `pulse` | 脉搏、节律、波形 | pulse, rhythm | health |
| `layers` | 层次、分层 | layers, stack | abstract |
| `check` | 完成、通过 | check, done | status |

`pulse`、`shield` 这类词是通用科普示例，不代表任何产品或诊疗建议。

## 新增一张图标

1. 按上面的规格画 24 网格的线标，文件名为 `svg/<id>.svg`。
2. 在清单里增加一条，`id`、文件名和中英文标签一起写。
3. 跑 `python3 checks/run_all.py`。未登记的 SVG 会被拒绝，登记了但文件缺失也会被拒绝。
