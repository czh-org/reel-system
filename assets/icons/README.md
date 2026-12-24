# 受控图标

[返回总索引](../../INDEX.md)

图标是受控零件，不是随手下的装饰。清单在 [manifest.json](manifest.json)，原文件在 `svg/`。这些线标均为本仓库原创，随仓库使用 AGPL-3.0 许可。v0.2 在原有 7 个图标上扩展到 30 个，覆盖通用讲解、数据趋势和健康科普机制。

## 线条规格

每一张 SVG 的根节点必须同时满足：

- `viewBox="0 0 24 24"`
- `fill="none"`
- `stroke="currentColor"`
- `stroke-width="2"`
- `stroke-linecap="round"`
- `stroke-linejoin="round"`

不要在子节点上改线宽或改成实心。不要加 `<script>`、外链、事件属性、`style` 或嵌入对象。颜色由调用方把 `currentColor` 指到主题角色上。参考适配器按这个规格把 SVG 栅格化到画布，不接受清单之外的文件。

## 语义映射

清单里的 `labels.zh` 与 `labels.en` 是中英文说法，给剪辑和脚本检索用。`category` 是分类，`tags` 是用途。组件参数写的是 `id`，不是中文名。

| id | 中文 | 英文 | 分类 | 用途 |
| --- | --- | --- | --- | --- |
| `sun` | 太阳、白天、日出 | sun, day | time | 白天、日出、节律起点 |
| `moon` | 月亮、夜晚 | moon, night | time | 夜晚、节律终点 |
| `clock` | 时钟、时长 | clock, duration | time | 时长、时段 |
| `calendar` | 日历、日期 | calendar, date | time | 日期、周期 |
| `check` | 完成、通过 | check, done | status | 完成、通过 |
| `x-mark` | 关闭、未通过 | close, dismiss | status | 关闭、未通过 |
| `alert` | 提醒、注意 | alert, caution | status | 需要留意的提示 |
| `info` | 说明、信息 | info, note | status | 补充说明 |
| `shield` | 防护、屏障 | shield, barrier | object | 防护、屏障 |
| `lock` | 锁、限制 | lock, restricted | object | 锁定、限制 |
| `battery` | 电量、储备 | battery, reserve | object | 储备、剩余 |
| `flame` | 火焰、热度 | flame, heat | object | 热度、强度 |
| `droplet` | 水滴、湿度 | droplet, moisture | object | 液体、湿度 |
| `leaf` | 叶片、生长 | leaf, growth | object | 生长、自然 |
| `flask` | 烧瓶、实验 | flask, experiment | object | 实验、配制 |
| `microscope` | 显微镜、观察 | microscope, observe | object | 观察、显微示意 |
| `pulse` | 脉搏、节律、波形 | pulse, rhythm | health | 节律波形 |
| `heart` | 心形、关怀 | heart, care | health | 关怀、循环 |
| `activity` | 活动、监测 | activity, monitor | health | 活动监测 |
| `capsule` | 胶囊、制剂 | capsule, dose | health | 制剂示意 |
| `brain` | 大脑、认知 | brain, cognition | health | 认知、机制 |
| `layers` | 层次、分层 | layers, stack | abstract | 分层结构 |
| `arrow-right` | 向右、前进 | arrow right, forward | abstract | 方向、下一步 |
| `arrow-up` | 向上、上升 | arrow up, rise | abstract | 上升方向 |
| `bar-chart` | 柱状、对比 | bar chart, compare | abstract | 柱状对比 |
| `trend-up` | 上升趋势、走高 | trend up, increase | abstract | 趋势走高 |
| `target` | 目标、焦点 | target, focus | abstract | 目标、焦点 |
| `sparkles` | 闪光、强调 | sparkles, emphasis | abstract | 轻度强调 |
| `zap` | 闪电、能量 | bolt, energy | abstract | 能量、瞬时 |
| `star` | 星标、要点 | star, highlight | abstract | 标出要点 |

`pulse`、`heart`、`capsule`、`flask` 这类词是通用科普示例，不代表任何产品、品牌或诊疗建议。

## 新增一张图标

1. 按上面的规格画 24 网格的线标，文件名为 `svg/<id>.svg`。
2. 在清单里增加一条，`id`、文件名、分类和中英文标签一起写。
3. 跑 `python3 checks/run_all.py`。未登记的 SVG 会被拒绝，登记了但文件缺失也会被拒绝。v0.2 登记了 30 个；校验要求清单至少 24 个，线条规格不变。
