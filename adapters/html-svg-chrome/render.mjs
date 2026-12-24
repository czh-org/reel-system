#!/usr/bin/env node
// 用法：node render.mjs <input.html> <out-dir> [--duration 3|6|10] [--theme vox-sand-light]
//       [--aspect 9:16] [--compliance none] [--stills 0,1.5] [--font-dir dir] [--fps 30]
import fs from "node:fs";
import path from "node:path";
import { spawn } from "node:child_process";
import { pathToFileURL } from "node:url";
import puppeteer from "puppeteer-core";
import { buildThemeCss, computeSafePixels, resolveFontDir, resolveTheme } from "./theme-css.mjs";
import { evaluateCompliance } from "./compliance.mjs";

const REPO_ROOT = path.resolve(import.meta.dirname, "../..");
const VALID_TIERS = new Set([3, 6, 10]);

export function findChromeExecutable() {
  const candidates = [
    process.env.REEL_CHROME_PATH,
    "/usr/bin/google-chrome",
    "/usr/bin/google-chrome-stable",
    "/usr/bin/chromium",
    "/usr/bin/chromium-browser",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  ].filter(Boolean);
  for (const bin of candidates) {
    if (fs.existsSync(bin)) return bin;
  }
  throw new Error("未找到系统 Chrome 或 Chromium，请通过 REEL_CHROME_PATH 指定路径。");
}

function readRepoVersion() {
  const versionPath = path.join(REPO_ROOT, "VERSION");
  return fs.readFileSync(versionPath, "utf8").trim();
}

export async function renderHtmlClip(options) {
  const {
    htmlFile,
    outDir,
    duration = 3,
    themeId = "vox-sand-light",
    aspectKey = "9:16",
    compliancePacks = ["none"],
    stills = null,
    fps = 30,
    fontDir: explicitFontDir = null,
    strictFonts = false,
  } = options;

  if (!VALID_TIERS.has(duration)) {
    throw new Error(`时长必须是 3、6 或 10 秒，当前传入：${duration}`);
  }

  const theme = resolveTheme(themeId, REPO_ROOT);
  const fontDir = resolveFontDir(explicitFontDir, REPO_ROOT);
  const { css: themeCss, aspect, hasBrandFonts, loadedFiles } = buildThemeCss(theme, aspectKey, fontDir);
  const safePx = computeSafePixels(aspect);

  fs.mkdirSync(outDir, { recursive: true });
  const framesDir = path.join(outDir, "frames");
  fs.rmSync(framesDir, { recursive: true, force: true });
  fs.mkdirSync(framesDir, { recursive: true });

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

  const usedFonts = new Set();
  const nonCustomFonts = [];
  const safeViolations = [];
  const seenTexts = new Set();
  let titleText = "";
  const writtenStills = [];

  try {
    const page = await browser.newPage();
    await page.setViewport({ width: aspect.width, height: aspect.height, deviceScaleFactor: 1 });
    await page.evaluateOnNewDocument(
      (payload) => {
        window.REEL_THEME = payload;
      },
      { id: theme.id, colors: theme.colors, typography: theme.typography, spacing: theme.spacing, aspect, safePx }
    );
    await page.goto(pathToFileURL(path.resolve(htmlFile)).href, { waitUntil: "networkidle0" });
    await page.addStyleTag({ content: themeCss });
    await page.evaluate(async (cjkFamily, latinFamily) => {
      if (document.fonts && document.fonts.ready) {
        await Promise.allSettled([
          ...["400", "500", "600", "700", "800"].map((w) => document.fonts.load(`${w} 40px ${cjkFamily}`, "示意对比")),
          ...["400", "500", "600", "700"].map((w) => document.fonts.load(`${w} 40px ${latinFamily}`, "0123456789:AB")),
        ]);
        await document.fonts.ready;
      }
    }, theme.fonts.cjk.family, theme.fonts.latin.family);

    const frameTimes = stills ?? Array.from({ length: Math.round(duration * fps) }, (_, i) => i / fps);
    let idx = 0;
    for (const t of frameTimes) {
      await page.evaluate((time) => {
        if (typeof window.renderAt === "function") {
          window.renderAt(time);
        }
      }, t);
      const boxes = await page.evaluate(() => (typeof window.qaBoxes === "function" ? window.qaBoxes() : []));
      const txt = await page.evaluate(() => (typeof window.screenText === "function" ? window.screenText() : ""));
      if (txt) seenTexts.add(txt);
      if (!titleText) {
        titleText = await page.evaluate(() => {
          const el = document.querySelector(".title");
          return el ? (el.innerText || "").trim() : "";
        });
      }
      for (const b of boxes) {
        if (b.x0 < safePx.l - 0.5 || b.x1 > safePx.r + 0.5 || b.y0 < safePx.t - 0.5 || b.y1 > safePx.b + 0.5) {
          safeViolations.push({
            t: Number(t.toFixed(2)),
            id: b.id,
            x0: Math.round(b.x0),
            y0: Math.round(b.y0),
            x1: Math.round(b.x1),
            y1: Math.round(b.y1),
          });
        }
      }
      const filename = stills ? `still_${t.toFixed(2)}.png` : `${String(idx).padStart(4, "0")}.png`;
      const outPath = path.join(framesDir, filename);
      await page.screenshot({ path: outPath });
      if (stills) writtenStills.push(outPath);
      idx++;
    }

    const client = await page.createCDPSession();
    await client.send("DOM.enable");
    await client.send("CSS.enable");
    const { root } = await client.send("DOM.getDocument");
    const { nodeIds } = await client.send("DOM.querySelectorAll", { nodeId: root.nodeId, selector: ".qa" });
    for (const nid of nodeIds) {
      try {
        const { fonts } = await client.send("CSS.getPlatformFontsForNode", { nodeId: nid });
        for (const f of fonts) {
          usedFonts.add(`${f.familyName}(${f.isCustomFont ? "custom" : "system"})`);
          if (!f.isCustomFont) nonCustomFonts.push(f.familyName);
        }
      } catch {
        // 忽略无法查询字体的非文本节点
      }
    }
  } finally {
    await browser.close();
  }

  if (strictFonts && nonCustomFonts.length > 0) {
    throw new Error(`检测到系统字体回退：${[...new Set(nonCustomFonts)].join(", ")}`);
  }

  const clipId = path.basename(htmlFile, path.extname(htmlFile));
  const complianceEntries = [...seenTexts].map((text) => ({ shotId: clipId, text, isTitle: false }));
  if (titleText) {
    complianceEntries.push({ shotId: clipId, text: titleText, isTitle: true });
  }
  const complianceReport = evaluateCompliance(compliancePacks, complianceEntries, REPO_ROOT);

  const guide = {
    version: readRepoVersion(),
    mode: "broll",
    aspect: aspectKey,
    fps,
    duration,
    theme: theme.id,
    entries: [
      {
        id: clipId,
        component: "html-svg-chrome",
        start: 0,
        end: duration,
        cueIndex: null,
        note: titleText || clipId,
      },
    ],
  };

  const resolvedScene = {
    version: guide.version,
    theme: theme.id,
    aspect: aspectKey,
    width: aspect.width,
    height: aspect.height,
    safePx,
    duration,
    fps,
    fontDirLoaded: hasBrandFonts,
    loadedFontFiles: loadedFiles,
    usedFonts: [...usedFonts],
    safeViolations,
  };

  fs.writeFileSync(path.join(outDir, "guide.json"), JSON.stringify(guide, null, 2) + "\n");
  fs.writeFileSync(path.join(outDir, "compliance-report.json"), JSON.stringify(complianceReport, null, 2) + "\n");
  fs.writeFileSync(path.join(outDir, "scene.resolved.json"), JSON.stringify(resolvedScene, null, 2) + "\n");

  let videoPath = null;
  if (!stills) {
    videoPath = path.join(outDir, "video.mp4");
    await new Promise((resolve, reject) => {
      const proc = spawn(
        "ffmpeg",
        [
          "-y",
          "-loglevel",
          "error",
          "-framerate",
          String(fps),
          "-i",
          path.join(framesDir, "%04d.png"),
          "-c:v",
          "libx264",
          "-preset",
          "medium",
          "-crf",
          "16",
          "-pix_fmt",
          "yuv420p",
          "-r",
          String(fps),
          "-movflags",
          "+faststart",
          "-an",
          videoPath,
        ],
        { stdio: "inherit" }
      );
      proc.on("exit", (code) => (code === 0 ? resolve() : reject(new Error(`ffmpeg 退出码：${code}`))));
    });
  }

  return {
    outDir,
    videoPath,
    writtenStills,
    usedFonts: [...usedFonts],
    nonCustomFonts: [...new Set(nonCustomFonts)],
    hasBrandFonts,
    safeViolations,
    complianceReport,
  };
}

function parseCli(argv) {
  const args = argv.slice(2);
  if (args.length < 2 || args.includes("--help") || args.includes("-h")) {
    console.log(
      "用法: node render.mjs <input.html> <out-dir> [--duration 3|6|10] [--theme vox-sand-light] [--aspect 9:16] [--compliance none] [--stills 0,1.5] [--font-dir dir]"
    );
    process.exit(args.includes("--help") || args.includes("-h") ? 0 : 1);
  }
  const [htmlFile, outDir, ...rest] = args;
  const getFlag = (name, fallback = null) => {
    const idx = rest.indexOf(name);
    return idx >= 0 && rest[idx + 1] ? rest[idx + 1] : fallback;
  };
  const stillsRaw = getFlag("--stills");
  const compRaw = getFlag("--compliance", "none");
  return {
    htmlFile,
    outDir,
    duration: Number(getFlag("--duration", "3")),
    themeId: getFlag("--theme", "vox-sand-light"),
    aspectKey: getFlag("--aspect", "9:16"),
    compliancePacks: compRaw.split(",").map((s) => s.trim()).filter(Boolean),
    stills: stillsRaw ? stillsRaw.split(",").map(Number) : null,
    fps: Number(getFlag("--fps", "30")),
    fontDir: getFlag("--font-dir", null),
    strictFonts: rest.includes("--strict-fonts"),
  };
}

if (import.meta.url === pathToFileURL(process.argv[1]).href) {
  const opts = parseCli(process.argv);
  const result = await renderHtmlClip(opts);
  console.log(`[html-svg-chrome] 输出目录：${result.outDir}`);
  console.log(`[html-svg-chrome] 字体：${result.usedFonts.join(", ") || "无"}`);
  console.log(
    `[html-svg-chrome] 合规：${result.complianceReport.pass ? "PASS" : "FAIL"} | 安全区违规：${result.safeViolations.length}`
  );
  if (!result.complianceReport.pass || result.safeViolations.length > 0) {
    process.exit(1);
  }
}
