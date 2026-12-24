import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { pathToFileURL } from "node:url";

const REPO_ROOT = path.resolve(import.meta.dirname, "../..");

function isPlainObject(v) {
  return v !== null && typeof v === "object" && !Array.isArray(v);
}

function deepMerge(base, override) {
  const out = { ...base };
  for (const [k, v] of Object.entries(override)) {
    if (isPlainObject(v) && isPlainObject(out[k])) {
      out[k] = deepMerge(out[k], v);
    } else {
      out[k] = v;
    }
  }
  return out;
}

function loadThemeCatalog(repoRoot = REPO_ROOT) {
  const catalog = new Map();
  for (const dir of [path.join(repoRoot, "themes"), path.join(repoRoot, "overrides", "themes")]) {
    if (!fs.existsSync(dir)) continue;
    for (const entry of fs.readdirSync(dir)) {
      if (!entry.endsWith(".json") || entry.endsWith(".sample.json")) continue;
      const full = path.join(dir, entry);
      const data = JSON.parse(fs.readFileSync(full, "utf8"));
      if (data.id) catalog.set(data.id, data);
    }
  }
  return catalog;
}

export function resolveTheme(themeId, repoRoot = REPO_ROOT) {
  const catalog = loadThemeCatalog(repoRoot);
  const visited = new Set();
  function walk(id) {
    if (visited.has(id)) {
      throw new Error(`主题继承出现循环：${id}`);
    }
    const raw = catalog.get(id);
    if (!raw) {
      throw new Error(`找不到主题：${id}`);
    }
    visited.add(id);
    if (!raw.extends) {
      return structuredClone(raw);
    }
    const parent = walk(raw.extends);
    const merged = deepMerge(parent, raw);
    merged.extends = raw.extends;
    return merged;
  }
  return walk(themeId);
}

export function resolveFontDir(explicitDir, repoRoot = REPO_ROOT) {
  const candidates = [
    explicitDir,
    process.env.REEL_FONT_DIR,
    path.join(repoRoot, "fonts"),
    path.join(os.homedir(), ".local", "share", "fonts", "custom"),
    path.join(os.homedir(), "Library", "Fonts"),
  ].filter(Boolean);
  for (const dir of candidates) {
    if (fs.existsSync(dir) && fs.statSync(dir).isDirectory()) {
      return dir;
    }
  }
  return null;
}

export function buildFontFaceCss(theme, fontDir) {
  const rules = [];
  const loadedFiles = [];
  if (!fontDir) {
    return { css: "", loadedFiles, hasBrandFonts: false };
  }
  const cjk = theme.fonts?.cjk;
  if (cjk?.family && cjk.files) {
    for (const [weight, filename] of Object.entries(cjk.files)) {
      const filePath = path.join(fontDir, filename);
      if (fs.existsSync(filePath)) {
        const url = pathToFileURL(filePath).href;
        rules.push(
          `@font-face{font-family:'${cjk.family}';src:url('${url}') format('truetype');font-weight:${weight};font-style:normal;font-display:block;}`
        );
        loadedFiles.push(filename);
      }
    }
  }
  const latin = theme.fonts?.latin;
  if (latin?.family && latin.variable) {
    const filePath = path.join(fontDir, latin.variable);
    if (fs.existsSync(filePath)) {
      const url = pathToFileURL(filePath).href;
      rules.push(
        `@font-face{font-family:'${latin.family}';src:url('${url}') format('truetype');font-weight:100 900;font-style:normal;font-display:block;}`
      );
      loadedFiles.push(latin.variable);
    }
  }
  return {
    css: rules.join("\n"),
    loadedFiles,
    hasBrandFonts: loadedFiles.length > 0,
  };
}

function camelToKebab(str) {
  return str.replace(/([a-z0-9])([A-Z])/g, "$1-$2").toLowerCase();
}

export function buildThemeCss(theme, aspectKey = "9:16", fontDir = null) {
  const aspect = theme.aspects?.[aspectKey];
  if (!aspect) {
    throw new Error(`主题 ${theme.id} 未定义画幅 ${aspectKey}`);
  }
  const vars = [];
  for (const [role, hex] of Object.entries(theme.colors || {})) {
    vars.push(`  --rs-${camelToKebab(role)}: ${hex};`);
  }
  const cjkStack = [theme.fonts.cjk.family, ...(theme.fonts.cjk.fallback || [])]
    .map((f) => (f.includes(" ") ? `'${f}'` : f))
    .join(", ");
  const latinStack = [theme.fonts.latin.family, theme.fonts.cjk.family, ...(theme.fonts.latin.fallback || [])]
    .map((f) => (f.includes(" ") ? `'${f}'` : f))
    .join(", ");
  vars.push(`  --rs-font-cjk: ${cjkStack};`);
  vars.push(`  --rs-font-latin: ${latinStack};`);
  vars.push(`  --rs-canvas-w: ${aspect.width}px;`);
  vars.push(`  --rs-canvas-h: ${aspect.height}px;`);
  for (const [role, spec] of Object.entries(theme.typography?.roles || {})) {
    vars.push(`  --rs-size-${camelToKebab(role)}: ${spec.size}px;`);
    vars.push(`  --rs-weight-${camelToKebab(role)}: ${spec.weight};`);
    vars.push(`  --rs-lh-${camelToKebab(role)}: ${spec.lineHeight};`);
  }
  for (const [k, v] of Object.entries(theme.spacing || {})) {
    if (k === "unit") continue;
    vars.push(`  --rs-space-${k}: ${v}px;`);
  }
  for (const [k, v] of Object.entries(theme.space?.radius || {})) {
    vars.push(`  --rs-radius-${k}: ${v}px;`);
  }
  const fontBlock = buildFontFaceCss(theme, fontDir);
  const css = [fontBlock.css, ":root {", ...vars, "}"].filter(Boolean).join("\n");
  return { css, aspect, ...fontBlock };
}

export function computeSafePixels(aspect) {
  return {
    l: Math.round(aspect.width * aspect.safe.left),
    r: Math.round(aspect.width * (1 - aspect.safe.right)),
    t: Math.round(aspect.height * aspect.safe.top),
    b: Math.round(aspect.height * (1 - aspect.safe.bottom)),
  };
}
