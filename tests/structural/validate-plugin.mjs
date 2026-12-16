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
//   6. the Aimate config schema, its templates and every config example in the
//      docs agree: examples validate against the schema, and the slot and option
//      tables in config-schema.md match the schema and the skills that own them;
//      the config files of the Copilot evals validate too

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

// --- 6. Aimate config schema, templates and doc examples ---
// A small validator for the JSON Schema keywords aimate.schema.json uses, so
// the check stays dependency-free. Unknown keywords fail loudly.
const SCHEMA_KEYWORDS = new Set([
  "$schema", "$id", "$defs", "$ref", "title", "description", "type", "const", "enum",
  "required", "properties", "additionalProperties", "items", "minItems", "uniqueItems",
  "minLength", "pattern", "oneOf",
]);

function schemaErrors(schema, value, root, path = "$") {
  for (const k of Object.keys(schema)) {
    if (!SCHEMA_KEYWORDS.has(k)) return [`${path}: schema keyword "${k}" unsupported by validate-plugin.mjs`];
  }
  if (schema.$ref) {
    const target = schema.$ref.replace(/^#\//, "").split("/").reduce((o, key) => o?.[key], root);
    if (!target) return [`${path}: unresolved $ref ${schema.$ref}`];
    return schemaErrors(target, value, root, path);
  }
  const errs = [];
  const isObj = value !== null && typeof value === "object" && !Array.isArray(value);
  const typeOk = {
    object: isObj, array: Array.isArray(value), string: typeof value === "string",
    boolean: typeof value === "boolean", integer: Number.isInteger(value), number: typeof value === "number",
  };
  if (schema.type && !typeOk[schema.type]) return [`${path}: expected ${schema.type}`];
  if ("const" in schema && value !== schema.const) errs.push(`${path}: expected ${JSON.stringify(schema.const)}`);
  if (schema.enum && !schema.enum.includes(value)) errs.push(`${path}: ${JSON.stringify(value)} not in ${JSON.stringify(schema.enum)}`);
  if (typeof value === "string") {
    if (schema.minLength && value.length < schema.minLength) errs.push(`${path}: shorter than ${schema.minLength}`);
    if (schema.pattern && !new RegExp(schema.pattern).test(value)) errs.push(`${path}: ${JSON.stringify(value)} does not match ${schema.pattern}`);
  }
  if (isObj) {
    for (const r of schema.required ?? []) if (!(r in value)) errs.push(`${path}: missing "${r}"`);
    for (const [k, v] of Object.entries(value)) {
      const sub = schema.properties?.[k];
      if (sub) errs.push(...schemaErrors(sub, v, root, `${path}.${k}`));
      else if (schema.additionalProperties === false) errs.push(`${path}: unknown key "${k}"`);
      else if (typeof schema.additionalProperties === "object") errs.push(...schemaErrors(schema.additionalProperties, v, root, `${path}.${k}`));
    }
  }
  if (Array.isArray(value)) {
    if (schema.minItems && value.length < schema.minItems) errs.push(`${path}: fewer than ${schema.minItems} items`);
    if (schema.uniqueItems && new Set(value.map((v) => JSON.stringify(v))).size !== value.length) errs.push(`${path}: duplicate items`);
    if (schema.items) value.forEach((v, i) => errs.push(...schemaErrors(schema.items, v, root, `${path}[${i}]`)));
  }
  if (schema.oneOf) {
    const matches = schema.oneOf.map((s) => schemaErrors(s, value, root, path));
    const ok = matches.filter((m) => m.length === 0).length;
    if (ok !== 1) {
      errs.push(ok ? `${path}: matches ${ok} oneOf branches` : `${path}: matches no oneOf branch (${matches.map((m) => m[0]).join(" | ")})`);
    }
  }
  return errs;
}

const cfgRel = "plugins/aimate/skills/configure-aimate";
const cfgSchema = readJson(`${cfgRel}/assets/aimate.schema.json`);
if (cfgSchema) {
  const validateConfig = (value, label) => {
    for (const e of schemaErrors(cfgSchema, value, cfgSchema)) fail(`${label}: ${e}`);
  };

  // Templates hold {placeholders} the wizard fills in; substitute valid values.
  const templatesDir = join(repoRoot, cfgRel, "assets/templates");
  for (const f of readdirSync(templatesDir).filter((f) => /^aimate.*\.json$/.test(f))) {
    const rel = `${cfgRel}/assets/templates/${f}`;
    const filled = readFileSync(join(templatesDir, f), "utf8")
      .replace(/"mcp:\{([a-z-]+)\}"/g, '"mcp:$1"')
      .replace(/"\{[a-z-]+\}"/g, '"none"');
    try {
      validateConfig(JSON.parse(filled), rel);
    } catch (e) {
      fail(`${rel}: invalid JSON (${e.message})`);
    }
  }

  // Config files the Copilot behavioral evals put in their fixture repos.
  const evalCases = join(repoRoot, "evals/copilot/cases");
  if (existsSync(evalCases)) {
    for (const c of readdirSync(evalCases)) {
      const wd = join(evalCases, c, "workdir");
      if (!existsSync(wd)) continue;
      for (const f of readdirSync(wd).filter((f) => /^\.aimate(\.local)?\.json$/.test(f))) {
        const rel = `evals/copilot/cases/${c}/workdir/${f}`;
        const value = readJson(rel);
        if (value) validateConfig(value, rel);
      }
    }
  }

  // Config examples in the docs. A fragment is completed with "version": 1.
  // In config-schema.md every json block is a config example and must parse.
  const docFiles = [
    `${cfgRel}/references/config-schema.md`,
    `${cfgRel}/references/resolve-config.md`,
    `${cfgRel}/SKILL.md`,
    "plugins/aimate/README.md",
    "README.md",
  ];
  const configKeys = new Set(Object.keys(cfgSchema.properties));
  for (const rel of docFiles) {
    const text = readFileSync(join(repoRoot, rel), "utf8");
    const strict = rel.endsWith("config-schema.md");
    for (const m of text.matchAll(/^([ \t]*)```json\n([\s\S]*?)^\1```/gm)) {
      const line = text.slice(0, m.index).split("\n").length;
      let value;
      try {
        value = JSON.parse(m[2]);
      } catch (e) {
        if (strict) fail(`${rel}:${line}: config example is not valid JSON (${e.message})`);
        continue;
      }
      const keys = value && typeof value === "object" && !Array.isArray(value) ? Object.keys(value) : [];
      if (!keys.length || !keys.every((k) => configKeys.has(k))) {
        if (strict) fail(`${rel}:${line}: json block is not an Aimate config example`);
        continue;
      }
      validateConfig({ version: 1, ...value }, `${rel}:${line}`);
    }
  }

  // Slot and option tables in config-schema.md must match the schema, and each
  // default skill must resolve its own slot.
  const docText = readFileSync(join(repoRoot, cfgRel, "references/config-schema.md"), "utf8");
  const docSlots = new Map();
  for (const m of docText.matchAll(/^\| `([a-z-]+)` \| `([a-z-]+)` \| `aimate:([a-z-]+)` \|/gm)) {
    docSlots.set(`${m[1]}.${m[2]}`, m[3]);
  }
  const schemaSlots = [];
  for (const [stage, def] of Object.entries(cfgSchema.properties.stages.properties)) {
    for (const [slot, sub] of Object.entries(def.properties)) {
      if (sub.$ref === "#/$defs/slot") schemaSlots.push(`${stage}.${slot}`);
    }
  }
  for (const s of schemaSlots) if (!docSlots.has(s)) fail(`config-schema.md: slot ${s} is in the schema but not in the slot table`);
  for (const [slot, skill] of docSlots) {
    if (!schemaSlots.includes(slot)) {
      fail(`config-schema.md: slot ${slot} is in the slot table but not in the schema`);
      continue;
    }
    const skillFile = join(skillsRoot, skill, "SKILL.md");
    if (!existsSync(skillFile)) fail(`config-schema.md: slot ${slot} defaults to missing skill ${skill}`);
    else if (!readFileSync(skillFile, "utf8").includes(`resolve slot \`${slot}\``)) {
      fail(`plugins/aimate/skills/${skill}/SKILL.md: does not resolve its slot \`${slot}\` (## Aimate configuration)`);
    }
  }
  const schemaOptions = Object.keys(cfgSchema.$defs.options.properties);
  const docOptions = new Map();
  for (const m of docText.matchAll(/^\| `([a-z-]+)` \| `([a-z-]+)` \| `/gm)) {
    if (existsSync(join(skillsRoot, m[1]))) docOptions.set(m[2], m[1]);
  }
  for (const o of schemaOptions) if (!docOptions.has(o)) fail(`config-schema.md: option ${o} is in the schema but not in the options table`);
  for (const [o, skill] of docOptions) {
    if (!schemaOptions.includes(o)) fail(`config-schema.md: option ${o} is in the options table but not in the schema`);
    else if (!readFileSync(join(skillsRoot, skill, "SKILL.md"), "utf8").includes(`\`${o}\``)) {
      fail(`plugins/aimate/skills/${skill}/SKILL.md: never mentions its option \`${o}\``);
    }
  }
}

// --- report ---
if (failures.length) {
  console.error(`FAIL — ${failures.length} structural violation(s):\n`);
  for (const f of failures) console.error(`  • ${f}`);
  process.exit(1);
}
console.log(`OK — ${skillDirs.length} skills validated, versions consistent, links resolve, all within ${LINE_BUDGET}-line budget, Aimate config examples match the schema.`);
