#!/usr/bin/env python3
"""Local gitignored incremental state manager for security-verify."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

SHARED_CONFIG_PATTERNS = (
    re.compile(r"(^|/)(auth|middleware|security|cors|session|jwt|guard|policy|rbac|acl)", re.IGNORECASE),
    re.compile(r"(^|/)(package\.json|package-lock\.json|pnpm-lock\.yaml|yarn\.lock|composer\.lock|requirements.*\.txt|pyproject\.toml|go\.mod|Cargo\.lock)$"),
    re.compile(r"(^|/)(next\.config|vite\.config|nuxt\.config|settings\.py|Startup\.cs|Program\.cs|config/)", re.IGNORECASE),
)


def _git(repo, *args, strip_output=True):
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        capture_output=True,
        text=True,
    )
    out = proc.stdout.strip() if strip_output else proc.stdout.rstrip("\r\n")
    return proc.returncode, out


def resolve_state_path(repo):
    repo_path = Path(repo).resolve()
    rc, git_dir = _git(repo_path, "rev-parse", "--git-dir")
    if rc == 0 and git_dir:
        gpath = Path(git_dir)
        if not gpath.is_absolute():
            gpath = (repo_path / gpath).resolve()
        return gpath / "security-verify-state.json"
    digest = hashlib.sha256(str(repo_path).encode("utf-8")).hexdigest()[:12]
    return Path(tempfile.gettempdir()) / f"security-verify-{digest}-state.json"


def current_git_info(repo):
    rc, head = _git(repo, "rev-parse", "--short", "HEAD")
    commit = head if rc == 0 and head else "unknown"
    rc_s, status = _git(repo, "status", "--porcelain", "-z", strip_output=False)
    dirty_files = []
    if rc_s == 0 and status:
        entries = status.split("\0")
        i = 0
        while i < len(entries):
            entry = entries[i]
            i += 1
            if len(entry) < 4:
                continue
            dirty_files.append(entry[3:])
            if entry[0] in "RC":
                # -z renames are followed by a separate entry holding the old path
                if i < len(entries) and entries[i]:
                    dirty_files.append(entries[i])
                i += 1
    return commit, dirty_files


def changed_since(repo, prior_commit):
    changed = set()
    diff_ok = True
    if prior_commit and prior_commit != "unknown":
        rc, out = _git(repo, "diff", "--name-only", "-z", f"{prior_commit}..HEAD")
        if rc == 0:
            changed.update(f for f in out.split("\0") if f)
        else:
            diff_ok = False
    _, dirty = current_git_info(repo)
    changed.update(dirty)
    return sorted(changed), diff_ok


def is_shared_config(path):
    return any(p.search(path) for p in SHARED_CONFIG_PATTERNS)


def diff_state(repo):
    state_path = resolve_state_path(repo)
    commit, dirty = current_git_info(repo)
    if not state_path.exists():
        return {
            "state_path": str(state_path),
            "has_prior_state": False,
            "recommended_mode": "full",
            "current_commit": commit,
            "dirty_files": dirty,
            "prior_commit": None,
            "changed_files": dirty,
            "shared_config_changed": False,
            "prior_findings": [],
            "unchanged_tested_routes": [],
        }

    saved = json.loads(state_path.read_text(encoding="utf-8"))
    prior_commit = saved.get("commit", "unknown")
    changed, diff_ok = changed_since(repo, prior_commit)
    changed_set = set(changed)
    shared_changed = [f for f in changed if is_shared_config(f)]

    unchanged_routes = []
    for entry in saved.get("tested_routes", []):
        source_file = entry.get("file", "")
        if source_file and source_file not in changed_set:
            unchanged_routes.append(entry)

    recommended = "full" if shared_changed or prior_commit == "unknown" or not diff_ok else "incremental"
    return {
        "state_path": str(state_path),
        "has_prior_state": True,
        "recommended_mode": recommended,
        "current_commit": commit,
        "dirty_files": dirty,
        "prior_commit": prior_commit,
        "changed_files": changed,
        "shared_config_changed": bool(shared_changed),
        "shared_config_files": shared_changed,
        "prior_findings": saved.get("open_findings", []),
        "unchanged_tested_routes": unchanged_routes,
    }


def save_state(repo, payload):
    state_path = resolve_state_path(repo)
    commit, dirty = current_git_info(repo)
    data = {
        "commit": payload.get("commit") or commit,
        "dirty": bool(dirty),
        "target_url": payload.get("target_url", ""),
        "tested_at": payload.get("tested_at", ""),
        "tested_routes": payload.get("tested_routes", []),
        "open_findings": payload.get("open_findings", []),
    }
    state_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = state_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    tmp.replace(state_path)
    return {"state_path": str(state_path), "commit": data["commit"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Local incremental state manager for security-verify.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_path = sub.add_parser("path", help="Print resolved local state file path.")
    p_path.add_argument("repo")

    p_diff = sub.add_parser("diff", help="Compare current repo against prior verification state.")
    p_diff.add_argument("repo")

    p_save = sub.add_parser("save", help="Save run state locally.")
    p_save.add_argument("repo")
    p_save.add_argument("--input", required=True, help="JSON file with tested_routes and open_findings.")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "path":
            out = {"state_path": str(resolve_state_path(args.repo))}
        elif args.cmd == "diff":
            out = diff_state(args.repo)
        elif args.cmd == "save":
            payload = json.loads(Path(args.input).read_text(encoding="utf-8"))
            out = save_state(args.repo, payload)
        else:
            raise ValueError(f"Unknown command: {args.cmd}")
    except Exception as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 1

    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
