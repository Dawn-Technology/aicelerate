#!/usr/bin/env python3
"""Assemble and validate a security-verify Markdown report with secret-leak checks."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys

SKILL = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = SKILL / "references" / "REPORT-TEMPLATE.md"
SEVERITY_ORDER = ("Critical", "High", "Medium", "Low")
SEVERITY_ICONS = {"Critical": "🔴", "High": "🟠", "Medium": "🟡", "Low": "🟢"}

SECRET_LEAK_PATTERNS = (
    ("JWT token", re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]+")),
    ("Bearer token", re.compile(r"Authorization:\s*Bearer\s+(?!<)[A-Za-z0-9._-]{16,}", re.IGNORECASE)),
    ("Raw Cookie value", re.compile(r"Cookie:\s*[A-Za-z0-9_.-]+=(?!<REDACTED>|<[A-Z_]+>)[A-Za-z0-9._%/+-]{12,}", re.IGNORECASE)),
    ("Cookie pair after first", re.compile(r"Cookie:[^\n]*;\s*[A-Za-z0-9_.-]+=(?!<)[A-Za-z0-9._%/+-]{12,}", re.IGNORECASE)),
    ("curl cookie/bearer/basic auth", re.compile(r"(?:-b|--cookie|--oauth2-bearer|-u|--user)\s+['\"]?(?!<)[A-Za-z0-9._%/+:=-]{12,}")),
    ("Secret assignment", re.compile(r"(?i)\b(?:password|passwd|secret|token|api[_-]?key)\b['\"]?\s*[=:]\s*['\"]?(?!<)[A-Za-z0-9._%/+-]{8,}")),
    ("API key prefix", re.compile(r"\b(?:ghp_[A-Za-z0-9]{20,}|sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})\b")),
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_for_secrets(text):
    hits = []
    for label, pattern in SECRET_LEAK_PATTERNS:
        if pattern.search(text):
            hits.append(label)
    if hits:
        raise ValueError(f"Potential unredacted secret(s) detected in report: {', '.join(hits)}")


def format_findings(findings):
    if not findings:
        return "_No confirmed vulnerabilities found in the tested scope._"
    rank = {level: idx for idx, level in enumerate(SEVERITY_ORDER)}
    ordered = sorted(findings, key=lambda f: rank[f["severity"]])
    blocks = []
    for idx, f in enumerate(ordered, 1):
        sev = f["severity"]
        icon = SEVERITY_ICONS[sev]
        blocks.append(
            f"### F{idx}: {f['title']}\n\n"
            f"- **Severity:** {icon} {sev}\n"
            f"- **Vector:** {f['vector']}\n"
            f"- **Endpoint:** `{f['endpoint']}`\n"
            f"- **Code Location:** `{f['code_location']}`\n"
            f"- **Impact:** {f['impact']}\n\n"
            f"**Runtime Proof:**\n\n{f['proof']}\n\n"
            f"**Reproducer:**\n\n```bash\n{f['reproducer'].strip()}\n```\n\n"
            f"**Recommended Fix:** {f['fix']}\n\n"
            f"**Suggested Regression Test:** {f['regression_test']}"
        )
    return "\n\n---\n\n".join(blocks)


def format_dev_artifacts(items):
    if not items:
        return "_None._"
    rows = [
        "| Observation | Why Dev-Only | What to Verify in Prod |",
        "|---|---|---|",
    ]
    for item in items:
        obs = item["observation"].replace("|", "\\|")
        why = item["reason"].replace("|", "\\|")
        prod = item["verify_in_prod"].replace("|", "\\|")
        rows.append(f"| {obs} | {why} | {prod} |")
    return "\n".join(rows)


def format_summary_headline(counts):
    nonzero = []
    zeros = []
    for level in SEVERITY_ORDER:
        c = counts[level]
        if c:
            word = "finding" if c == 1 else "findings"
            nonzero.append(f"{c} {level} {word}")
        else:
            zeros.append(f"0 {level}")
    if not nonzero:
        return "**0 confirmed findings.**"
    suffix = f" ({', '.join(zeros)})" if zeros else ""
    return f"**{', '.join(nonzero)}**{suffix}"


def format_defense_held(items):
    if not items:
        return "_None._"
    rows = [
        "| Check | Endpoint | Result |",
        "|---|---|---|",
    ]
    for item in items:
        chk = (item.get("check") or item.get("hypothesis") or "").replace("|", "\\|")
        ep = item["endpoint"].replace("|", "\\|")
        res = item["result"].replace("|", "\\|")
        rows.append(f"| {chk} | `{ep}` | {res} |")
    return "\n".join(rows)


def validate_data(data):
    for key in ("project_name", "date", "target_url", "git_commit", "run_mode"):
        require(isinstance(data.get(key), str) and data[key].strip(), f"Missing required field: {key}")
    require(data["run_mode"] in ("full", "incremental"), "run_mode must be 'full' or 'incremental'")

    findings = data.get("findings", [])
    require(isinstance(findings, list), "findings must be a list")
    for idx, f in enumerate(findings, 1):
        require(f.get("severity") in SEVERITY_ICONS, f"Finding #{idx}: invalid severity {f.get('severity')!r}")
        for field in ("title", "vector", "endpoint", "code_location", "impact", "proof", "reproducer", "fix", "regression_test"):
            require(isinstance(f.get(field), str) and f[field].strip(), f"Finding #{idx}: missing {field}")

    for idx, a in enumerate(data.get("dev_artifacts", []), 1):
        for field in ("observation", "reason", "verify_in_prod"):
            require(isinstance(a.get(field), str) and a[field].strip(), f"dev_artifacts[{idx}]: missing {field}")

    held = data.get("defense_held") if "defense_held" in data else data.get("not_exploitable", [])
    for idx, n in enumerate(held, 1):
        label = n.get("check") or n.get("hypothesis")
        require(isinstance(label, str) and label.strip(), f"defense_held[{idx}]: missing check")
        for field in ("endpoint", "result"):
            require(isinstance(n.get(field), str) and n[field].strip(), f"defense_held[{idx}]: missing {field}")


def render_report(data):
    validate_data(data)
    findings = data.get("findings", [])
    dev_artifacts = data.get("dev_artifacts", [])
    defense_held = data.get("defense_held") if "defense_held" in data else data.get("not_exploitable", [])

    counts = Counter(f["severity"] for f in findings)
    dev_flags = ", ".join(data.get("dev_flags") or []) or "None detected"
    asvs_report = data.get("asvs_report") or "None"

    replacements = {
        "{{project_name}}": data["project_name"],
        "{{date}}": data["date"],
        "{{target_url}}": data["target_url"],
        "{{git_commit}}": data["git_commit"],
        "{{run_mode}}": data["run_mode"],
        "{{asvs_report}}": asvs_report,
        "{{dev_flags}}": dev_flags,
        "{{summary_headline}}": format_summary_headline(counts),
        "{{count_critical}}": str(counts["Critical"]),
        "{{count_high}}": str(counts["High"]),
        "{{count_medium}}": str(counts["Medium"]),
        "{{count_low}}": str(counts["Low"]),
        "{{count_total}}": str(len(findings)),
        "{{checks_run}}": str(len(findings) + len(defense_held)),
        "{{count_defense_held}}": str(len(defense_held)),
        "{{count_dev_artifacts}}": str(len(dev_artifacts)),
        "{{findings_section}}": format_findings(findings),
        "{{dev_artifacts_section}}": format_dev_artifacts(dev_artifacts),
        "{{defense_held_section}}": format_defense_held(defense_held),
    }

    rendered = TEMPLATE_PATH.read_text(encoding="utf-8")
    for placeholder, value in replacements.items():
        rendered = rendered.replace(placeholder, value)

    check_for_secrets(rendered)
    return rendered


def main(argv=None):
    parser = argparse.ArgumentParser(description="Assemble and validate a security-verify report.")
    parser.add_argument("--input", required=True, help="Path to report-data.json")
    parser.add_argument("--output", required=True, help="Output Markdown path")
    args = parser.parse_args(argv)

    try:
        data = json.loads(Path(args.input).read_text(encoding="utf-8"))
        rendered = render_report(data)
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(rendered, encoding="utf-8")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    print(f"OK: wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
