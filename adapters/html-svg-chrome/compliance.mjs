import fs from "node:fs";
import path from "node:path";

const REPO_ROOT = path.resolve(import.meta.dirname, "../..");

export function loadCompliancePack(packId, repoRoot = REPO_ROOT) {
  const candidates = [
    path.join(repoRoot, "overrides", "compliance", `${packId}.json`),
    path.join(repoRoot, "compliance", `${packId}.json`),
  ];
  for (const file of candidates) {
    if (fs.existsSync(file)) {
      return JSON.parse(fs.readFileSync(file, "utf8"));
    }
  }
  throw new Error(`找不到合规规则包：${packId}`);
}

export function evaluateCompliance(packIds, entries, repoRoot = REPO_ROOT) {
  const ids = packIds.length ? packIds : ["none"];
  const findings = [];
  for (const packId of ids) {
    const pack = loadCompliancePack(packId, repoRoot);
    if (pack.enabled === false) continue;
    for (const rule of pack.rules || []) {
      if (rule.kind === "forbidden-substring") {
        for (const entry of entries) {
          for (const term of rule.terms || []) {
            if (entry.text.includes(term)) {
              findings.push({
                pack: packId,
                ruleId: rule.id,
                severity: rule.severity,
                shotId: entry.shotId,
                term,
                message: rule.message?.zh || rule.id,
              });
            }
          }
        }
      } else if (rule.kind === "max-length" && typeof rule.maxLength === "number") {
        for (const entry of entries) {
          if (entry.isTitle && entry.text.length > rule.maxLength) {
            findings.push({
              pack: packId,
              ruleId: rule.id,
              severity: rule.severity,
              shotId: entry.shotId,
              length: entry.text.length,
              maxLength: rule.maxLength,
              message: rule.message?.zh || rule.id,
            });
          }
        }
      }
    }
  }
  const hasError = findings.some((f) => f.severity === "error");
  return {
    packs: ids,
    pass: !hasError,
    findings,
  };
}
