# 合规规则

[返回总索引](../INDEX.md)

规则包是可插拔的。渲染器把画面上的文字和场景参数交给规则包，得到通过或失败。公开库只展示结构，不存放任何机构的内部词表。

| 文件 | 作用 |
| --- | --- |
| [none.json](none.json) | 空包。不检查词表。规则数组必须保持为空。 |
| [example-general-cn.json](example-general-cn.json) | 通用中文示例。演示“禁用子串”和“标题宜短”两种规则种类。 |

场景的 `compliance` 字段写包 id，可以写多个。`none` 不会抵消另一个包。

## 规则种类

- `forbidden-substring`：命中词条则按严重级别处理。校验脚本会对示例文案执行严重级别为 `error` 的禁用词。
- `required-substring`：要求出现某个说法，例如固定的克制表述。v0.1 的示例包没有使用它。
- `max-length`：提示某个长度。组件 Schema 里的 `maxLength` 才是机器强制的字数上限。

## 私有词表

正式项目在本地 `overrides/compliance/` 新建同结构的 JSON，不要提交。适配器在公开包之后加载这个目录。不要把客户名单、未公开的禁词或内部代号写进本目录。
