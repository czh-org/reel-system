# 标准样片

[返回总索引](../INDEX.md)

这里是三张标准样片，用作视觉基准。`editorial-light` 和 `dark-tech` 由 `python-pillow` 生成，单元格都是 `9:16`，分别用浅色编辑感和深色技术主题，画同一组组件和昼夜节律母题。`vox-sand-light` 由 `html-svg-chrome` 生成，是四格 `9:16` 拼版，展示曲线、昼夜过渡、开关机制和双线对比。

| 文件 | 主题 |
| --- | --- |
| [editorial-light-contact-sheet.webp](editorial-light-contact-sheet.webp) | `editorial-light` |
| [dark-tech-contact-sheet.webp](dark-tech-contact-sheet.webp) | `dark-tech` |
| [vox-sand-light-contact-sheet.webp](vox-sand-light-contact-sheet.webp) | `vox-sand-light`（`html-svg-chrome` 四格拼版） |

`editorial-light` 和 `dark-tech` 两张图各包含：昼夜节律、双曲线对比、倍数柱、堆叠利用率、粒子占比、等轴排队、步骤清单，以及五种机制。底部是受控图标。单文件必须小于 256 KiB，因此用 WebP 存放，不走 Git LFS（Git 大文件存储）。

## 重新生成

```bash
python3 -m pip install -r adapters/python-pillow/requirements.txt
export REEL_FONT_DIR=/path/to/fonts
python3 adapters/python-pillow/generate_golden.py
node adapters/html-svg-chrome/generate_golden.mjs
```

目录里要有 MiSans 的五档静态文件和 `Geist-VariableFont_wght.ttf`。脚本会核对实际加载的字体文件名。落到 Noto、DejaVu 或其他回退字体时直接退出，不会把回退字体画进样片。`python3 checks/run_all.py` 不生成样片，也不要求本机安装这两套字体。

数据图取动画落定的一帧。等轴排队取队列还在、闸口正在放行的时刻。机制取各自最容易读懂的时刻。昼夜节律用示例里的 `progress` 0.65，太阳停在黄昏附近。

## 怎么对比

把新图和这份已入库的图并排打开，按 [验收清单](../specs/REVIEW_CHECKLIST.md) 看：主色是否只有一个、竖屏底部有没有压进安全区、图标线是否一样粗、文字有没有变成方块。不要把 `.mp4` 放进这个目录。
