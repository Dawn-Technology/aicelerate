#!/usr/bin/env node
// Tier 1 structural validation for the aicelerate marketplace and the aimate plugin.
// Deterministic and dependency-free; runs in CI and blocks merge.
//
// Checks:
//   1. marketplace.json parses, every plugin source path exists, versions match plugin.json
//   2. plugin.json parses and its version matches the latest RELEASE_NOTES.md entry
//   3. every skill directory has a SKILL.md with frontmatter name + description,
//      and the frontmatter name matches the directory name; the frontmatter is
//      read strictly, so YAML that js-yaml or PyYAML would reject fails here
//   4. every relative markdown link in a skill's SKILL.md and references/ resolves
//   5. no SKILL.md exceeds the line budget

import { readFileSync, readdirSync, existsSync, statSync } from "node:fs";
import { join, dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const LINE_BUDGET = 500; // the one knob: max lines per SKILL.md

const repoRoot = resolve(dirname(fileURLToPath(import.meta.url)), "..", "..");
const failures = [];
const fail = (msg) => failures.push(msg);

function readJson(relPath) {
  const abs = join(repoRoot, relPath);
  if (!existsSync(abs)) {
    fail(`${relPath}: file missing`);
    return null;
  }
  try {
    return JSON.parse(readFileSync(abs, "utf8"));
  } catch (e) {
    fail(`${relPath}: invalid JSON (${e.message})`);
    return null;
  }
}

// Frontmatter reader, strict for the YAML that skills use: top-level `key: value`
// pairs with plain, quoted or `>`/`|` block scalar values, and nested blocks such
// as `metadata:` made of `key: value` lines and `- item` lists. A value that a
// strict parser (js-yaml, PyYAML safe_load) rejects or reads differently fails
// here, without a YAML library, so the check stays dependency-free.
const BLOCK_SCALAR = /^[>|](?:[1-9][+-]?|[+-][1-9]?)?(?:\s+#.*)?$/;
const EMPTY_FLOW = /^(?:\[\s*\]|\{\s*\})(?:\s+#.*)?$/;
const KEY_LINE = /^([A-Za-z_][\w.-]*):(?=\s|$)\s*(.*)$/;
const DQ_HEX_ESCAPES = { x: 2, u: 4, U: 8 };
const DQ_ESCAPES = new Set([..."0abt\tnvfre \"/\\N_LP"]);
const QUOTE_HINT = "wrap the value in double quotes";

// Reads the quoted scalar that `s` starts with. Returns { value, rest } or { error }.
function readQuoted(s) {
  const q = s[0];
  let value = "";
  for (let i = 1; i < s.length; i++) {
    const c = s[i];
    if (c === q && q === "'" && s[i + 1] === "'") {
      value += "'";
      i++;
    } else if (c === q) {
      return { value: value.replace(/[ \t]*\n[ \t]*/g, " "), rest: s.slice(i + 1) };
    } else if (c === "\\" && q === '"') {
      const e = s[i + 1];
      const hexLen = Object.hasOwn(DQ_HEX_ESCAPES, e) ? DQ_HEX_ESCAPES[e] : 0;
      if (hexLen) {
        const hex = s.slice(i + 2, i + 2 + hexLen);
        if (!new RegExp(`^[0-9A-Fa-f]{${hexLen}}$`).test(hex)) return { error: `has an invalid escape "\\${e}${hex}" in a double-quoted value` };
        value += String.fromCodePoint(parseInt(hex, 16));
        i += 1 + hexLen;
      } else if (e === "\n" || DQ_ESCAPES.has(e)) {
        value += e === "\n" ? "" : e;
        i++;
      } else {
        return { error: `has an invalid escape "\\${e ?? ""}" in a double-quoted value; write a literal backslash as "\\\\"` };
      }
    } else {
      value += c;
    }
  }
  return { error: `opens a ${q === '"' ? "double" : "single"} quote that is never closed` };
}

// Why an unquoted (plain) scalar is unsafe, or null. Continuation lines of a
// multi-line plain scalar only get the checks that apply mid-value.
function plainProblem(v, firstLine) {
  if (firstLine) {
    if (/^[-?:](?:\s|$)/.test(v)) return `is an unquoted value starting with "${v[0]} ", a YAML indicator; ${QUOTE_HINT}`;
    if ("[]{},#&*!|>%@`".includes(v[0])) return `is an unquoted value starting with "${v[0]}", a YAML indicator; ${QUOTE_HINT}`;
  } else if (v.startsWith("#")) {
    return `continues on a line starting with "#", which YAML reads as a comment; ${QUOTE_HINT}`;
  }
  if (/:(?:\s|$)/.test(v)) return `is an unquoted value containing ": ", which strict YAML parsers reject (mapping values are not allowed here); ${QUOTE_HINT}`;
  if (/\s#/.test(v)) return `is an unquoted value containing " #", which YAML reads as the start of a comment; ${QUOTE_HINT}`;
  return null;
}

// Checks one value. `more` holds the indented lines that follow it. Returns
// { value } when it is fine, or { error }.
function readValue(v, more) {
  if (v[0] === '"' || v[0] === "'") {
    const r = readQuoted([v, ...more.map((l) => l.trim())].join("\n"));
    if (r.error) return r;
    if (!/^(?:[ \t]+#.*)?\s*$/.test(r.rest)) return { error: `has text after its closing quote; quote the whole value` };
    return { value: r.value };
  }
  if (EMPTY_FLOW.test(v)) return { value: "" };
  const cont = more.map((l) => l.trim()).filter(Boolean);
  for (const [n, part] of [v, ...cont].entries()) {
    const why = plainProblem(part, n === 0);
    if (why) return { error: why };
  }
  return { value: [v, ...cont].join(" ") };
}

// Checks a nested block (the indented lines under `parent:`).
function checkNested(parent, block, bad) {
  let skipDeeperThan = -1; // inside a nested block scalar: skip its content lines
  let lastKey = parent;
  for (const line of block) {
    if (!line.trim() || /^\s*#/.test(line)) continue;
    const indent = line.match(/^\s*/)[0].length;
    if (skipDeeperThan >= 0 && indent > skipDeeperThan) continue;
    skipDeeperThan = -1;
    let body = line.trim();
    let path = lastKey;
    const item = body.match(/^-(?:\s+(.*)|$)/);
    if (item) body = item[1] ?? "";
    const kv = body.match(KEY_LINE);
    if (kv) {
      path = lastKey = `${parent}.${kv[1]}`;
      body = kv[2];
    } else if (!item) {
      bad(parent, `has a line that is neither "key: value" nor "- item": ${JSON.stringify(line.trim())}`);
      continue;
    }
    if (!body || body.startsWith("#")) continue; // opens a deeper nested block
    if (BLOCK_SCALAR.test(body)) {
      skipDeeperThan = indent;
      continue;
    }
    const r = readValue(body, []);
    if (r.error) bad(path, r.error);
  }
}

function parseFrontmatter(text, relPath) {
  if (!text.startsWith("---")) {
    fail(`${relPath}: missing frontmatter`);
    return {};
  }
  const end = text.indexOf("\n---", 3);
  if (end === -1) {
    fail(`${relPath}: unterminated frontmatter`);
    return {};
  }
  const bad = (key, why) => fail(`${relPath}: frontmatter "${key}" ${why}`);
  const lines = text.slice(3, end).split(/\r?\n/).slice(1);
  const fields = {};
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (!line.trim() || line.startsWith("#")) continue;
    // The indented and blank lines after a key belong to its value.
    const more = [];
    while (i + 1 < lines.length && (!lines[i + 1].trim() || /^\s/.test(lines[i + 1]))) more.push(lines[++i]);
    const m = line.match(KEY_LINE);
    if (!m || /^\s/.test(line)) {
      fail(`${relPath}: frontmatter line ${JSON.stringify(line.trim())} is not a top-level "key: value" pair`);
      continue;
    }
    const [, key, raw] = m;
    if (Object.hasOwn(fields, key)) bad(key, `appears twice; strict YAML parsers reject duplicate keys`);
    const v = raw.trimEnd();
    if (!v || v.startsWith("#")) {
      checkNested(key, more, bad);
      fields[key] = more.some((l) => l.trim()) ? {} : "";
    } else if (BLOCK_SCALAR.test(v)) {
      fields[key] = more.map((l) => l.trim()).filter(Boolean).join(" ");
    } else {
      const r = readValue(v, more);
      if (r.error) bad(key, r.error);
      fields[key] = r.value ?? v; // already reported; don't also report it missing
    }
  }
  return fields;
}

// --- 1. marketplace.json ---
const marketplace = readJson("marketplace.json");
const pluginEntries = marketplace?.plugins ?? [];
for (const entry of pluginEntries) {
  const src = entry.source?.replace(/^\.\//, "");
  if (!src || !existsSync(join(repoRoot, src))) {
    fail(`marketplace.json: plugin "${entry.name}" source "${entry.source}" does not exist`);
  }
}

// --- 1b. no tracked symlinks, and the .claude-plugin mirrors stay identical ---
// A committed symlink materializes as a text file holding its target path on
// checkouts with core.symlinks=false (typical for Windows clones), which breaks
// plugin installation with a JSON parse error. Mirrors must be real, equal files.
import { execSync } from "node:child_process";
try {
  const symlinks = execSync("git ls-files -s", { cwd: repoRoot, encoding: "utf8" })
    .split("\n")
    .filter((l) => l.startsWith("120000"))
    .map((l) => l.split("\t")[1]);
  for (const s of symlinks) fail(`${s}: tracked as a symlink — commit a real file instead (symlinks break core.symlinks=false checkouts)`);
} catch {
  /* not a git checkout (e.g. exported archive): the mirror checks below still apply */
}
for (const [mirror, source] of [
  [".claude-plugin/marketplace.json", "marketplace.json"],
  ["plugins/aimate/.claude-plugin/plugin.json", "plugins/aimate/plugin.json"],
]) {
  const abs = join(repoRoot, mirror);
  if (!existsSync(abs)) fail(`${mirror}: file missing (the Claude Code CLI reads from here)`);
  else if (readFileSync(abs, "utf8") !== readFileSync(join(repoRoot, source), "utf8")) {
    fail(`${mirror}: differs from ${source} — keep both identical`);
  }
}

// --- 2. plugin.json vs marketplace.json vs RELEASE_NOTES.md ---
const pluginJson = readJson("plugins/aimate/plugin.json");
if (pluginJson) {
  const marketEntry = pluginEntries.find((p) => p.name === "aimate");
  if (marketEntry && marketEntry.version !== pluginJson.version) {
    fail(`version mismatch: marketplace.json has ${marketEntry.version}, plugin.json has ${pluginJson.version}`);
  }
  const notesPath = join(repoRoot, "plugins/aimate/RELEASE_NOTES.md");
  if (!existsSync(notesPath)) {
    fail("plugins/aimate/RELEASE_NOTES.md: file missing");
  } else {
    const latest = readFileSync(notesPath, "utf8").match(/^## (\d+\.\d+\.\d+)/m)?.[1];
    if (!latest) {
      fail("RELEASE_NOTES.md: no '## x.y.z' version heading found");
    } else if (latest !== pluginJson.version) {
      fail(`version mismatch: RELEASE_NOTES.md latest is ${latest}, plugin.json has ${pluginJson.version}`);
    }
  }
}

// --- 3, 4, 5. skills ---
const skillsRoot = join(repoRoot, "plugins/aimate/skills");
const skillDirs = existsSync(skillsRoot)
  ? readdirSync(skillsRoot).filter((d) => statSync(join(skillsRoot, d)).isDirectory())
  : (fail("plugins/aimate/skills: directory missing"), []);

function checkLinks(absFile, relFile) {
  const text = readFileSync(absFile, "utf8");
  // [label](target) — skip images' size suffixes, absolute URLs, anchors, mailto
  for (const m of text.matchAll(/\[[^\]]*\]\(([^)\s]+)\)/g)) {
    const target = m[1];
    if (/^(https?:|mailto:|#)/.test(target)) continue;
    if (/^(…|\.{3})$/.test(target)) continue; // placeholder link in example content
    const clean = target.split("#")[0];
    if (!clean) continue;
    if (!existsSync(resolve(dirname(absFile), clean))) {
      fail(`${relFile}: broken relative link "${target}"`);
    }
  }
}

for (const dir of skillDirs) {
  const rel = `plugins/aimate/skills/${dir}`;
  const skillFile = join(skillsRoot, dir, "SKILL.md");
  if (!existsSync(skillFile)) {
    fail(`${rel}: SKILL.md missing`);
    continue;
  }
  const text = readFileSync(skillFile, "utf8");
  const fm = parseFrontmatter(text, `${rel}/SKILL.md`);
  if (!fm.name) fail(`${rel}/SKILL.md: frontmatter missing "name"`);
  else if (fm.name !== dir) fail(`${rel}/SKILL.md: frontmatter name "${fm.name}" != directory "${dir}"`);
  if (!fm.description) fail(`${rel}/SKILL.md: frontmatter missing "description"`);

  const lines = text.split("\n").length;
  if (lines > LINE_BUDGET) fail(`${rel}/SKILL.md: ${lines} lines exceeds budget of ${LINE_BUDGET}`);

  checkLinks(skillFile, `${rel}/SKILL.md`);
  const refsDir = join(skillsRoot, dir, "references");
  if (existsSync(refsDir)) {
    for (const f of readdirSync(refsDir).filter((f) => f.endsWith(".md"))) {
      checkLinks(join(refsDir, f), `${rel}/references/${f}`);
    }
  }
}

// --- report ---
if (failures.length) {
  console.error(`FAIL — ${failures.length} structural violation(s):\n`);
  for (const f of failures) console.error(`  • ${f}`);
  process.exit(1);
}
console.log(`OK — ${skillDirs.length} skills validated, versions consistent, links resolve, all within ${LINE_BUDGET}-line budget.`);
