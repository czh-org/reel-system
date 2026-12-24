# 适配器

[返回总索引](../INDEX.md)

Adapter（适配器）把设计系统交到某个渲染引擎手上。契约写在 [interface.md](interface.md)，不绑定某一种引擎。仓库附带两个可运行的实现：[python-pillow](python-pillow/README.md)（Python + Pillow）和 [html-svg-chrome](html-svg-chrome/README.md)（HTML / SVG + 无头 Chrome）。两者都只是多种落点中的一种。

输入永远是三份已通过校验的数据，外加零个或多个合规包：

- 合并继承之后的主题
- 场景 JSON
- 图标清单和对应 SVG

输出是两种交付之一：

- 独立 B-roll 视频包
- 透明通道叠加层，外加一份剪辑对照表

视频文件留在渲染目录，不提交进本仓库。GitHub 上的免费工作流跑 `python3 checks/run_all.py`，并跑参考适配器的短冒烟。完整成片和抽帧仍由外部机器人或本地按需执行。标准拼版在 [golden/](../golden/README.md)。

## 接入任何一个引擎

1. 拒绝非法输入。缺字段就停，不要静默补一个色值或一张野图标。
2. 颜色只从主题角色取，图标只从清单取，缓动只用白名单里的四个名字。
3. 写出视频（或透明叠加）以及 `guide.json`。对照表用场景里的时间，不另编一套时间码。

## 三种常见落点

**Python。** 参考实现见 [python-pillow](python-pillow/README.md)：读入主题、场景、图标目录，逐帧绘制，再调用本机的编码工具。字体从环境变量 `REEL_FONT_CJK`、`REEL_FONT_LATIN` 找，找不到再用主题里的回退家族。不要把编码参数写进场景 Schema。

**HTML / Web。** 可运行实现见 [html-svg-chrome](html-svg-chrome/README.md)（无头 Chrome + SVG）；也可接入 HyperFrames 等同类引擎。 把主题角色变成样式变量，把场景镜头变成时间轴上的节点。页面只引用清单里的 SVG。导出透明叠加时保留透明通道。

**React，例如 Remotion。** 用一个主题上下文提供角色色，用场景的 `shots` 或 `cues` 对应组合。组件参数原样传入，不要在前端再放宽字数上限。

三种落点的输入输出必须与 [interface.md](interface.md) 一致。引擎私有字段留在适配器内部。
