# 结构约束

[返回总索引](../INDEX.md)

这里的 JSON Schema（JSON 结构约束）是文件形状的唯一来源。散文规范不能代替它。仓库版本只写在根目录 [VERSION](../VERSION)，这些文件不再各自抄一份。校验脚本实现了这些文件实际用到的草案 2020-12 子集：`type`、`required`、`properties`、`additionalProperties`、`pattern`、长度与数值范围、`items`、`enum`、`const`、`allOf`、`anyOf`、`oneOf`、`if` / `then` / `else`、文档内 `$ref`。不要写入校验器不认识的关键字，否则检查会失败。

| 文件 | 管什么 |
| --- | --- |
| [theme.schema.json](theme.schema.json) | 主题。`extends` 为 `null` 时必须写全；为另一个主题 id 时可以只覆盖色彩等局部 Design Token（设计令牌）。 |
| [scene.schema.json](scene.schema.json) | 分镜。`broll` 是独立成片；`srt-package` 是按字幕时间轴包装的整片。 |
| [component.schema.json](component.schema.json) | 组件和母题的参数锁：类型、是否必填、字数、个数、变体。 |
| [icon-manifest.schema.json](icon-manifest.schema.json) | 图标清单和统一线条规格。 |
| [compliance.schema.json](compliance.schema.json) | 可插拔规则包。 |

场景里的 `params` 会再按对应组件的 `schema.json` 检查一遍。主题继承会先合并再检查色彩角色是否齐全。
