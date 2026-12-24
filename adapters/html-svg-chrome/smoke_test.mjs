#!/usr/bin/env node
// 最小冒烟测试：用 vox-sand-light 主题渲染 1 张静帧到临时目录，校验输出后自动清理。
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { renderHtmlClip } from "./render.mjs";

const ADAPTER_DIR = import.meta.dirname;
const tmpDir = fs.mkdtempSync(path.join(os.tmpdir(), "reel-html-smoke-"));

try {
  const htmlPath = path.join(tmpDir, "smoke.html");
  const cssUrl = pathToFileURL(path.join(ADAPTER_DIR, "vox-theme.css")).href;
  const engineUrl = pathToFileURL(path.join(ADAPTER_DIR, "vox-engine.js")).href;

  const html = `<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <link rel="stylesheet" href="${cssUrl}" />
  <script src="${engineUrl}"></script>
</head>
<body>
  <div class="kicker qa" data-qa="kicker" style="left:80px;top:180px;">
    <span class="dot"></span><span>示意</span>
  </div>
  <h1 class="title qa" data-qa="title" style="left:80px;top:260px;">一天中的数值变化</h1>
  <div class="takeaway qa" data-qa="takeaway" style="left:80px;top:1440px;width:920px;height:96px;">
    <span>不是一条直线</span><span class="sep"></span><span>随时间起伏</span>
  </div>
  <script>
    window.renderAt = function (t) {
      const p = window.easeOutCubic(window.prog(t, 0, 1));
      document.querySelector(".title").style.opacity = String(p);
      window.splitFonts(document.body);
    };
  </script>
</body>
</html>`;

  fs.writeFileSync(htmlPath, html, "utf8");
  const outDir = path.join(tmpDir, "out");
  const result = await renderHtmlClip({
    htmlFile: htmlPath,
    outDir,
    duration: 3,
    themeId: "vox-sand-light",
    aspectKey: "9:16",
    compliancePacks: ["example-general-cn"],
    stills: [1.5],
    strictFonts: false,
  });

  if (result.writtenStills.length !== 1) {
    throw new Error(`期望输出 1 张静帧，实际：${result.writtenStills.length}`);
  }
  const pngStat = fs.statSync(result.writtenStills[0]);
  if (pngStat.size === 0) {
    throw new Error("生成的静帧 PNG 为空文件");
  }
  if (!result.complianceReport.pass) {
    throw new Error("合规检查未通过：" + JSON.stringify(result.complianceReport.findings));
  }
  if (result.safeViolations.length > 0) {
    throw new Error("安全区检查未通过：" + JSON.stringify(result.safeViolations));
  }
  for (const requiredFile of ["guide.json", "compliance-report.json", "scene.resolved.json"]) {
    if (!fs.existsSync(path.join(outDir, requiredFile))) {
      throw new Error(`缺少标准输出文件：${requiredFile}`);
    }
  }

  console.log(`[PASS] html-svg-chrome 冒烟测试通过（静帧 ${pngStat.size} bytes，0 项安全区违规）`);
  if (!result.hasBrandFonts) {
    console.log("[INFO] 当前环境未配置 REEL_FONT_DIR（MiSans / Geist），已回退到系统字体，跳过严格字体校验。");
  } else if (result.nonCustomFonts.length > 0) {
    console.log(`[WARN] 检测到部分系统字体回退：${result.nonCustomFonts.join(", ")}`);
  } else {
    console.log(`[PASS] 已确认加载自定义字体：${result.usedFonts.join(", ")}`);
  }
} finally {
  fs.rmSync(tmpDir, { recursive: true, force: true });
}
