#!/usr/bin/env node
// Validates technique cards: plugins/aimate/skills/*/techniques/*.md
// Rules: references/card-format.md of the test-design skill. No dependencies.
import { readdirSync, readFileSync, existsSync } from "node:fs";
import { join, dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "../..");
const skillsDir = join(root, "plugins/aimate/skills");
const ORIGINS = ["derived", "risk-based", "charter"];
const STATUSES = ["stable", "experimental"];
const COSTS = ["low", "medium", "high"];
const problems = [];
let cards = 0;
const fail = (f, m) => problems.push(`${f}: ${m}`);

function parseFront(text) {
  const m = text.match(/^---\n([\s\S]*?)\n---\n/);
  if (!m) return null;
  const out = { ask: [], applies: {} };
  let block = null, cur = null;
  for (const raw of m[1].split("\n")) {
    const line = raw.replace(/\s+#.*$/, "");
    if (!line.trim()) continue;
    if (/^ask:\s*$/.test(line)) { block = "ask"; continue; }
    if (/^applies:\s*$/.test(line)) { block = "applies"; continue; }
    const top = line.match(/^([a-z-]+):\s*(.*)$/);
    if (top && !line.startsWith(" ")) { block = null; out[top[1]] = top[2].trim(); continue; }
    if (block === "ask") {
      let a = line.match(/^\s+- id:\s*(.+)$/);
      if (a) { cur = { id: a[1].trim() }; out.ask.push(cur); continue; }
      a = line.match(/^\s+q:\s*(.+)$/);
      if (a && cur) cur.q = a[1].trim();
    } else if (block === "applies") {
      const a = line.match(/^\s+(specified|mentioned):\s*\[(.*)\]\s*$/);
      if (a) out.applies[a[1]] = a[2].split(",").map(s => s.trim()).filter(Boolean);
    }
  }
  return out;
}

for (const skill of readdirSync(skillsDir)) {
  const dir = join(skillsDir, skill, "techniques");
  if (!existsSync(dir)) continue;
  const ids = new Set();
  for (const file of readdirSync(dir).filter(f => f.endsWith(".md"))) {
    cards++;
    const rel = `${skill}/techniques/${file}`;
    const text = readFileSync(join(dir, file), "utf8");
    const c = parseFront(text);
    if (!c) { fail(rel, "no front matter"); continue; }
    if (c.id !== file.replace(/\.md$/, "")) fail(rel, `id "${c.id}" must equal the file name`);
    if (!/^[a-z][a-z0-9-]*$/.test(c.id || "")) fail(rel, "id must be kebab-case");
    if (ids.has(c.id)) fail(rel, "duplicate id"); ids.add(c.id);
    if (!ORIGINS.includes(c.origin)) fail(rel, `origin must be one of ${ORIGINS}`);
    if (!STATUSES.includes(c.status)) fail(rel, `status must be one of ${STATUSES}`);
    if (!COSTS.includes(c.cost)) fail(rel, `cost must be one of ${COSTS}`);
    if (!c.ask.length) fail(rel, "needs at least one ask");
    const askIds = new Set();
    for (const a of c.ask) {
      if (!a.q || !a.q.endsWith("?")) fail(rel, `ask "${a.id}" needs a question ending in ?`);
      if (askIds.has(a.id)) fail(rel, `duplicate ask id "${a.id}"`); askIds.add(a.id);
    }
    for (const k of ["specified", "mentioned"]) {
      if (!c.applies[k]) fail(rel, `applies.${k} missing (use [] when none)`);
      for (const id of c.applies[k] || []) if (!askIds.has(id)) fail(rel, `applies.${k} uses unknown ask "${id}"`);
    }
    if (!(c.applies.specified || []).length) fail(rel, "applies.specified must list at least one ask");
    for (const l of text.matchAll(/\]\((?!https?:|#|mailto:)([^)#\s]+)/g)) {
      if (!existsSync(resolve(dir, l[1]))) fail(rel, `broken link ${l[1]}`);
    }
  }
}
if (problems.length) { console.error(problems.join("\n")); process.exit(1); }
console.log(`OK — ${cards} technique cards validated.`);
