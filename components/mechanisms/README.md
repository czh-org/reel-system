# 机制示意（mechanisms）

[返回组件目录](../README.md)

五种抽象机制，用 `variant` 切换。它们讲结构关系，不讲某个行业的专有名词。

| 变体 | 画面 |
| --- | --- |
| `channel-transport` | 东西从一端进入通道，从另一端离开 |
| `shell-assembly` | 内层和外层套在一起 |
| `barrier-crossing` | 一边被挡住，一边穿过去 |
| `structure-compare` | 完整与松散对照 |
| `micro-view` | 圆形视野里的示意对焦，不是真实显微照片 |

## 不适合

需要比例尺、图注或真实影像的科学插图。`micro-view` 的说明应写“示意”。

## 参数

每个变体只允许自己的字段，校验会拒绝混用。上限见 [schema.json](schema.json)，五种示例都在 [example.json](example.json)。

## 画幅与时长

四种画幅都可用。横屏可以等比留边。多步过程用长档 10 秒，单一动作用标准档或短档。
