#!/usr/bin/env node
// 生成 golden/vox-sand-light-contact-sheet.webp（四格 9:16 脱敏拼版，< 256 KiB）。
// 所有颜色均从 themes/vox-sand-light.json 与 themes/dark-tech.json 动态读取，不写死色值。
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawn } from "node:child_process";
import { pathToFileURL } from "node:url";
import puppeteer from "puppeteer-core";
import { buildThemeCss, resolveFontDir, resolveTheme } from "./theme-css.mjs";
import { findChromeExecutable } from "./render.mjs";

const ADAPTER_DIR = import.meta.dirname;
const REPO_ROOT = path.resolve(ADAPTER_DIR, "../..");
const OUT_WEBP = path.join(REPO_ROOT, "golden", "vox-sand-light-contact-sheet.webp");

const lightTheme = resolveTheme("vox-sand-light", REPO_ROOT);
const darkTheme = resolveTheme("dark-tech", REPO_ROOT);
const fontDir = resolveFontDir(null, REPO_ROOT);
const { css: themeCss, hasBrandFonts } = buildThemeCss(lightTheme, "9:16", fontDir);

const cssUrl = pathToFileURL(path.join(ADAPTER_DIR, "vox-theme.css")).href;
const engineUrl = pathToFileURL(path.join(ADAPTER_DIR, "vox-engine.js")).href;

function buildPanelHtml(panelIndex) {
  const lightJson = JSON.stringify(lightTheme.colors);
  const darkJson = JSON.stringify(darkTheme.colors);
  return `<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <link rel="stylesheet" href="${cssUrl}" />
  <script src="${engineUrl}"></script>
  <style>
    .axis-label { font-size: 28px; font-weight: 500; fill: var(--rs-sub); }
    .annot-label { font-size: 32px; font-weight: 600; fill: var(--rs-ink); }
    .sub-card { border-radius: 24px; padding: 32px 36px; border: 2px solid var(--rs-grid); background: var(--rs-surface); }
  </style>
</head>
<body>
  <div id="stage" style="position:relative;width:1080px;height:1920px;overflow:hidden;"></div>
  <script>
    const C = ${lightJson};
    const D = ${darkJson};
    const stage = document.getElementById("stage");
    const NS = "http://www.w3.org/2000/svg";

    function el(tag, attrs = {}, parent = stage) {
      const node = document.createElement(tag);
      for (const [k, v] of Object.entries(attrs)) {
        if (k === "style") Object.assign(node.style, v);
        else if (k === "html") node.innerHTML = v;
        else if (k === "text") node.textContent = v;
        else node.setAttribute(k, v);
      }
      parent.appendChild(node);
      return node;
    }

    function svgEl(tag, attrs = {}, parent) {
      const node = document.createElementNS(NS, tag);
      for (const [k, v] of Object.entries(attrs)) {
        if (k === "text") node.textContent = v;
        else node.setAttribute(k, String(v));
      }
      parent.appendChild(node);
      return node;
    }

    function addHeader(kickerText, titleText, opts = {}) {
      const kickerBg = opts.kickerBg || C.primarySoft;
      const dotColor = opts.dotColor || C.primary;
      const titleColor = opts.titleColor || C.ink;
      const kickerColor = opts.kickerColor || C.ink;
      const k = el("div", {
        class: "kicker qa",
        style: { left: "80px", top: "176px", background: kickerBg, color: kickerColor },
      });
      el("span", { class: "dot", style: { background: dotColor } }, k);
      el("span", { text: kickerText }, k);

      el("h1", {
        class: "title qa",
        text: titleText,
        style: { left: "80px", top: "268px", color: titleColor },
      });
    }

    function addTakeaway(leftText, rightText, opts = {}) {
      const bar = el("div", {
        class: "takeaway qa",
        style: {
          left: "80px",
          top: "1456px",
          width: "920px",
          height: "100px",
          background: opts.bg || C.surface,
          color: opts.color || C.ink,
          borderColor: opts.border || C.grid,
        },
      });
      el("span", { text: leftText }, bar);
      el("span", { class: "sep", style: { background: opts.sep || C.primary } }, bar);
      el("span", { text: rightText }, bar);
    }

    function curvePath(fn, x0, x1, steps = 90) {
      const pts = [];
      for (let i = 0; i <= steps; i++) {
        const x = x0 + ((x1 - x0) * i) / steps;
        const y = fn(x);
        pts.push((i === 0 ? "M" : "L") + x.toFixed(1) + " " + y.toFixed(1));
      }
      return pts.join(" ");
    }

    const panel = ${panelIndex};

    if (panel === 0) {
      // 格 1：曲线 — 一天中的数值变化
      addHeader("示意", "一天中的数值变化");
      const svg = svgEl("svg", { class: "chart", viewBox: "0 0 1080 1920" }, stage);
      const defs = svgEl("defs", {}, svg);
      const grad = svgEl("linearGradient", { id: "g1", x1: "0", y1: "0", x2: "0", y2: "1" }, defs);
      svgEl("stop", { offset: "0%", "stop-color": C.primary, "stop-opacity": "0.26" }, grad);
      svgEl("stop", { offset: "100%", "stop-color": C.primary, "stop-opacity": "0.02" }, grad);

      // 网格与坐标轴
      const xL = 120, xR = 960, yTop = 520, yBot = 1240;
      for (let i = 0; i < 4; i++) {
        const y = yTop + ((yBot - yTop) * i) / 3;
        svgEl("line", { x1: xL, y1: y, x2: xR, y2: y, stroke: C.grid, "stroke-width": 2, "stroke-dasharray": i === 3 ? "" : "8 8" }, svg);
      }

      const fn = window.monotone([
        [120, 1080],
        [330, 860],
        [540, 610],
        [740, 830],
        [960, 1020],
      ]);
      const dLine = curvePath(fn, xL, xR, 100);
      svgEl("path", { d: dLine + " L " + xR + " " + yBot + " L " + xL + " " + yBot + " Z", fill: "url(#g1)" }, svg);
      svgEl("path", { d: dLine, fill: "none", stroke: C.primary, "stroke-width": 8, "stroke-linecap": "round" }, svg);

      // 关键点标注：起点、峰值、回落
      const marks = [
        { x: 160, y: fn(160), label: "起点", dx: 48, dy: -64, fill: C.surface, stroke: C.grid },
        { x: 540, y: fn(540), label: "峰值", dx: 0, dy: -74, fill: C.primarySoft, stroke: C.primary },
        { x: 880, y: fn(880), label: "回落", dx: 12, dy: -78, fill: C.surface, stroke: C.grid },
      ];
      for (const m of marks) {
        svgEl("circle", { cx: m.x, cy: m.y, r: 14, fill: C.bg, stroke: C.primary, "stroke-width": 6 }, svg);
        const pill = el("div", {
          class: "pill qa",
          text: m.label,
          style: {
            left: Math.round(m.x + m.dx - 64) + "px",
            top: Math.round(m.y + m.dy - 26) + "px",
            background: m.fill,
            borderColor: m.stroke,
          },
        });
      }

      // 时间轴刻度：06:00 / 12:00 / 18:00
      for (const [x, label] of [[140, "06:00"], [540, "12:00"], [940, "18:00"]]) {
        svgEl("text", { x, y: yBot + 54, "text-anchor": "middle", class: "axis-label", text: label }, svg);
      }

      addTakeaway("不是一条直线", "随时间起伏");
    } else if (panel === 1) {
      // 格 2：昼夜过渡 — 从夜间到清晨（直接平滑改变底色，不叠加突兀衬板）
      stage.style.background = "linear-gradient(108deg, " + D.bg + " 0%, " + D.surface + " 32%, " + window.mix(D.surface, C.bg, 0.55) + " 58%, " + C.bg + " 86%)";

      addHeader("时间线", "从夜间到清晨", {
        kickerBg: window.rgba(D.ink, 0.14),
        kickerColor: D.ink,
        dotColor: C.accent,
        titleColor: D.ink,
      });

      const svg = svgEl("svg", { class: "chart", viewBox: "0 0 1080 1920" }, stage);
      const defs = svgEl("defs", {}, svg);
      const lineGrad = svgEl("linearGradient", { id: "g2", x1: "0", y1: "0", x2: "1", y2: "0" }, defs);
      svgEl("stop", { offset: "0%", "stop-color": D.primary }, lineGrad);
      svgEl("stop", { offset: "55%", "stop-color": C.accent }, lineGrad);
      svgEl("stop", { offset: "100%", "stop-color": C.primary }, lineGrad);

      const xL = 110, xR = 970, yBase = 1220;
      svgEl("line", { x1: xL, y1: yBase, x2: xR, y2: yBase, stroke: window.rgba(C.neutral, 0.45), "stroke-width": 2 }, svg);

      const fn = window.monotone([
        [110, 1060],
        [340, 1110],
        [560, 1040],
        [760, 810],
        [970, 620],
      ]);
      svgEl("path", { d: curvePath(fn, xL, xR, 100), fill: "none", stroke: "url(#g2)", "stroke-width": 9, "stroke-linecap": "round" }, svg);

      // 谷底标记（左侧暗区）
      svgEl("circle", { cx: 340, cy: fn(340), r: 14, fill: D.bg, stroke: D.primary, "stroke-width": 6 }, svg);
      el("div", {
        class: "pill qa",
        text: "谷底",
        style: {
          left: "272px",
          top: "988px",
          background: D.surface,
          color: D.ink,
          borderColor: D.grid,
        },
      });

      // 清晨上行标记（右侧亮区）
      svgEl("circle", { cx: 820, cy: fn(820), r: 14, fill: C.bg, stroke: C.primary, "stroke-width": 6 }, svg);
      el("div", {
        class: "pill qa",
        text: "清晨上行",
        style: {
          left: "700px",
          top: "636px",
          background: C.primarySoft,
          color: C.ink,
          borderColor: C.primary,
        },
      });

      // 00:00 / 06:00 时间刻度
      svgEl("text", { x: 150, y: yBase + 56, "text-anchor": "middle", class: "axis-label", style: "fill:" + D.ink, text: "00:00" }, svg);
      svgEl("text", { x: 760, y: yBase + 56, "text-anchor": "middle", class: "axis-label", style: "fill:" + C.ink, text: "06:00" }, svg);

      addTakeaway("夜间低位", "清晨逐步上行");
    } else if (panel === 2) {
      // 格 3：开关机制 — 清晨信号启动
      addHeader("机制", "清晨信号启动", {
        kickerBg: C.primarySoft,
        dotColor: C.secondary,
      });

      // 时间窗口徽章
      el("div", {
        class: "pill qa",
        text: "05:00 – 07:00 时间窗口",
        style: {
          left: "80px",
          top: "420px",
          background: C.surface,
          borderColor: C.grid,
          color: C.sub,
        },
      });

      // 两个信号开关卡（仅使用交接说明约定的文案：信号 A、信号 B、ON / OFF）
      const switches = [
        { name: "信号 A", state: "ON", offLabel: "OFF", active: true, top: 610, accent: C.positive },
        { name: "信号 B", state: "ON", offLabel: "OFF", active: true, top: 910, accent: C.primary },
      ];
      for (const sw of switches) {
        const card = el("div", {
          class: "card qa",
          style: {
            left: "80px",
            top: sw.top + "px",
            width: "920px",
            height: "196px",
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            padding: "0 48px",
            background: sw.active ? C.tint : C.surface,
            borderColor: sw.active ? sw.accent : C.grid,
          },
        });
        const leftBox = el("div", { style: { display: "flex", alignItems: "center", gap: "24px" } }, card);
        el("span", {
          style: {
            width: "24px",
            height: "24px",
            borderRadius: "50%",
            background: sw.accent,
            display: "inline-block",
          },
        }, leftBox);
        el("span", {
          text: sw.name,
          style: { fontSize: "48px", fontWeight: "700", color: sw.active ? C.ink : C.sub },
        }, leftBox);

        // OFF / ON 状态切换区
        const rightBox = el("div", { style: { display: "flex", alignItems: "center", gap: "20px" } }, card);
        el("span", {
          text: sw.offLabel,
          style: { fontSize: "28px", fontWeight: "600", color: C.neutral },
        }, rightBox);
        const toggle = el("div", {
          style: {
            width: "192px",
            height: "84px",
            borderRadius: "999px",
            background: sw.accent,
            display: "flex",
            alignItems: "center",
            justifyContent: "flex-end",
            padding: "10px 14px",
            gap: "16px",
          },
        }, rightBox);
        el("span", {
          text: sw.state,
          style: { fontSize: "32px", fontWeight: "700", color: C.onColor, marginRight: "8px" },
        }, toggle);
        el("span", {
          style: { width: "60px", height: "60px", borderRadius: "50%", background: C.onColor, display: "inline-block" },
        }, toggle);
      }

      const bar = el("div", {
        class: "takeaway qa",
        style: {
          left: "80px",
          top: "1456px",
          width: "920px",
          height: "100px",
          background: C.surface,
          color: C.ink,
          borderColor: C.grid,
        },
      });
      el("span", { text: "两个信号同时启动" }, bar);
    } else if (panel === 3) {
      // 格 4：双线对比 — 波动与平稳
      addHeader("对比", "波动与平稳", {
        kickerBg: C.primarySoft,
        dotColor: C.positive,
      });

      const svg = svgEl("svg", { class: "chart", viewBox: "0 0 1080 1920" }, stage);
      const xL = 110, xR = 970, yTop = 520, yBot = 1240;
      for (let i = 0; i < 4; i++) {
        const y = yTop + ((yBot - yTop) * i) / 3;
        svgEl("line", { x1: xL, y1: y, x2: xR, y2: y, stroke: C.grid, "stroke-width": 2, "stroke-dasharray": i === 3 ? "" : "8 8" }, svg);
      }

      // 波动曲线（负向强调色）
      const waveFn = window.monotone([
        [110, 940],
        [270, 580],
        [440, 1120],
        [620, 620],
        [800, 1090],
        [970, 790],
      ]);
      // 平稳曲线（正向强调色）
      const calmFn = window.monotone([
        [110, 920],
        [330, 860],
        [540, 835],
        [760, 855],
        [970, 845],
      ]);

      svgEl("path", { d: curvePath(waveFn, xL, xR, 120), fill: "none", stroke: C.negative, "stroke-width": 7, "stroke-dasharray": "14 10", "stroke-linecap": "round" }, svg);
      svgEl("path", { d: curvePath(calmFn, xL, xR, 120), fill: "none", stroke: C.positive, "stroke-width": 9, "stroke-linecap": "round" }, svg);

      // 图内标注：波动 · 平稳
      svgEl("circle", { cx: 270, cy: waveFn(270), r: 12, fill: C.bg, stroke: C.negative, "stroke-width": 5 }, svg);
      el("div", {
        class: "pill qa",
        text: "波动",
        style: {
          left: "214px",
          top: "476px",
          background: C.surface,
          color: C.negative,
          borderColor: C.negative,
        },
      });

      svgEl("circle", { cx: 760, cy: calmFn(760), r: 13, fill: C.bg, stroke: C.positive, "stroke-width": 6 }, svg);
      el("div", {
        class: "pill qa",
        text: "平稳",
        style: {
          left: "704px",
          top: "748px",
          background: C.tint,
          color: C.positive,
          borderColor: C.positive,
        },
      });

      addTakeaway("波动小", "曲线更平缓");
    }

    window.splitFonts(document.body);
  </script>
</body>
</html>`;
}

const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "reel-vox-golden-"));
try {
  const browser = await puppeteer.launch({
    executablePath: findChromeExecutable(),
    headless: true,
    args: [
      "--no-sandbox",
      "--allow-file-access-from-files",
      "--font-render-hinting=none",
      "--force-color-profile=srgb",
    ],
  });

  const panelPngs = [];
  try {
    const page = await browser.newPage();
    await page.setViewport({ width: 1080, height: 1920, deviceScaleFactor: 1 });
    for (let i = 0; i < 4; i++) {
      const htmlPath = path.join(tmpDir, `panel_${i}.html`);
      fs.writeFileSync(htmlPath, buildPanelHtml(i), "utf8");
      await page.goto(pathToFileURL(htmlPath).href, { waitUntil: "networkidle0" });
      await page.addStyleTag({ content: themeCss });
      await page.evaluate(async () => {
        if (document.fonts && document.fonts.ready) {
          await document.fonts.ready;
        }
      });
      const outPng = path.join(tmpDir, `panel_${i}.png`);
      await page.screenshot({ path: outPng });
      panelPngs.push(outPng);
    }
  } finally {
    await browser.close();
  }

  // 四格拼版（每格缩放到 540×960，拼接为 2160×960，输出 < 256 KiB WebP）
  await new Promise((resolve, reject) => {
    const proc = spawn(
      "ffmpeg",
      [
        "-y",
        "-loglevel",
        "error",
        "-i", panelPngs[0],
        "-i", panelPngs[1],
        "-i", panelPngs[2],
        "-i", panelPngs[3],
        "-filter_complex",
        `[0:v]scale=540:960,pad=560:980:10:10:color=${lightTheme.colors.grid}[p0];` +
        `[1:v]scale=540:960,pad=560:980:10:10:color=${lightTheme.colors.grid}[p1];` +
        `[2:v]scale=540:960,pad=560:980:10:10:color=${lightTheme.colors.grid}[p2];` +
        `[3:v]scale=540:960,pad=560:980:10:10:color=${lightTheme.colors.grid}[p3];` +
        "[p0][p1][p2][p3]hstack=inputs=4[out]",
        "-map", "[out]",
        "-c:v", "libwebp",
        "-quality", "82",
        "-compression_level", "6",
        OUT_WEBP,
      ],
      { stdio: "inherit" }
    );
    proc.on("exit", (code) => (code === 0 ? resolve() : reject(new Error(`ffmpeg 退出码：${code}`))));
  });

  const size = fs.statSync(OUT_WEBP).size;
  console.log(`[PASS] 已生成 ${path.relative(REPO_ROOT, OUT_WEBP)}（${(size / 1024).toFixed(1)} KiB，品牌字体：${hasBrandFonts ? "已加载" : "系统回退"}）`);
  if (size > 256 * 1024) {
    throw new Error(`生成文件超过 256 KiB：${size} bytes`);
  }
} finally {
  fs.rmSync(tmpDir, { recursive: true, force: true });
}
