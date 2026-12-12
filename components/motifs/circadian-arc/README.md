# 昼夜节律弧线（circadian-arc）

[返回母题目录](../README.md)

这是 v0.1 的第一个母题样板：用一条从早到晚的弧线，代替每个镜头各画一套太阳和月亮。

## 适合的口播

一天里的节奏、作息、从白天到夜晚的变化。时段沿弧线排列。

## 不适合

需要真实钟点或地理时区的信息图。这里是气质，不是时刻表。

## 怎么保持统一

- 图标只能是已登记的 `sun`、`moon`、`clock`。
- 时段 id 只能是 `dawn`、`morning`、`noon`、`dusk`、`night`，且不能重复。
- 轨道和文字颜色走主题角色，不在这里写色值。
- 缓动走白名单，弧线进度用 `linear` 或 `easeInOutCubic`。

参数上限见 [schema.json](schema.json)，示例见 [example.json](example.json)。新的场景母题请照这个目录的三件套来加，不要另存装饰 SVG。
