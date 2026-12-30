"""Shared parts of the live checks: running a real agent, and keeping this machine and the user's git setup out of it."""
import concurrent.futures
import contextlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NO_LOGIN = Path(__file__).resolve().parent / "no-login"
# GIT_DIR and friends are set inside a git hook and would point every git command here at the user's repository.
PRIVATE = ("GIT_", "GH_", "GITHUB_", "GITLAB_", "GLAB_", "JIRA_", "ATLASSIAN_", "SSH_AUTH_SOCK", "SSH_AGENT")
# The agent gets the same python as this script, and none of the user's git settings (such as commit signing) or
# logins: gh, glab and acli are replaced by commands that say nobody is logged in.
ENV = {**{k: v for k, v in os.environ.items() if not k.startswith(PRIVATE)},
       "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0",
       "GH_TOKEN": "none", "GH_CONFIG_DIR": str(NO_LOGIN / "none"), "GLAB_CONFIG_DIR": str(NO_LOGIN / "none"),
       "PATH": os.pathsep.join([str(NO_LOGIN), str(Path(sys.executable).parent), os.environ.get("PATH", "")])}
# No MCP servers, plugins, or hooks of the user either.
ALONE = ["--strict-mcp-config", "--setting-sources", "project,local"]


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True, env=ENV).stdout.strip()


def new_repo(folder):
    git(folder, "init", "-q", "-b", "main")
    git(folder, "config", "user.name", "eval")
    git(folder, "config", "user.email", "eval@example.invalid")
    git(folder, "add", "-A")
    git(folder, "commit", "-qm", "Shop")
    return git(folder, "rev-parse", "--short", "HEAD")


def snapshot(repo):
    """Everything about a checkout that a run must leave alone, uncommitted work included."""
    return (git(repo, "symbolic-ref", "HEAD"), git(repo, "rev-parse", "HEAD"), git(repo, "status", "--short"),
            git(repo, "diff", "HEAD"))


def leave_work(repo):
    """Work in progress of the user: an edited file and a new one."""
    with open(repo / "README.md", "a", encoding="utf-8") as readme:
        readme.write("A line I have not committed yet.\n")
    (repo / "notes.txt").write_text("my notes\n", encoding="utf-8")


def plain(text):
    """Without Markdown marks, so that bold or quoted words still match."""
    return re.sub(r"[*`]|^[>#\s]+", "", text, flags=re.M)


def claude(args, prompt, cwd, timeout, env=None):
    """(reply, cost); a run that ended in an error is an error here too."""
    done = subprocess.run(["claude", "-p", "--output-format", "json", *ALONE, *args], input=prompt, cwd=cwd,
                          capture_output=True, text=True, timeout=timeout, env={**ENV, **(env or {})})
    if done.returncode:
        raise RuntimeError(f"claude exited with {done.returncode}: {(done.stderr or done.stdout)[-300:]}")
    reply = json.loads(done.stdout)
    if reply.get("is_error") or not reply.get("result"):
        raise RuntimeError(f"the run ended without a result: {str(reply)[:300]}")
    return reply["result"], reply.get("total_cost_usd", 0)


@contextlib.contextmanager
def plugin_copy(plugin):
    """The plugin without its evals, which hold expected answers."""
    with tempfile.TemporaryDirectory(prefix="plugin-") as folder:
        copy = Path(folder).resolve() / "aimate"
        shutil.copytree(plugin, copy, ignore=shutil.ignore_patterns("evals", "__pycache__"))
        yield copy


def run_all(args, cases, run_case):
    """Run every case, print PASS or FAIL per run, and return the exit code."""
    known = {c["id"] for c in cases}
    unknown = set(args.case or []) - known
    if unknown:
        sys.exit(f"unknown case {sorted(unknown)}; known: {sorted(known)}")
    args.out.mkdir(parents=True, exist_ok=True)

    def one(job):
        case, number = job
        row = {"case": case["id"], "run": number, "cost": 0, "problems": []}
        try:
            run_case(case, number, plugin, args.out, row)
        except Exception as error:  # one broken run must not lose the others
            row["problems"].append(f"the run failed: {error!r}"[:500])
        return row

    jobs = [(c, n) for n in range(1, args.runs + 1) for c in cases if not args.case or c["id"] in args.case]
    with plugin_copy(args.plugin_dir) as plugin, concurrent.futures.ThreadPoolExecutor(args.jobs) as pool:
        rows = sorted(pool.map(one, jobs), key=lambda r: (r["case"], r["run"]))
    (args.out / "results.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    for r in rows:
        print(f"{'FAIL' if r['problems'] else 'PASS'}  {r['case']:<24} run {r['run']}  {r.get('note', '')}")
        for problem in r["problems"]:
            print(f"        - {problem}")
    passed = sum(not r["problems"] for r in rows)
    print(f"\n{passed}/{len(rows)} passed, ${sum(r['cost'] for r in rows):.2f}. Texts in {args.out}")
    return 0 if passed == len(rows) else 1


def arguments(doc, out, runs, jobs):
    import argparse
    parser = argparse.ArgumentParser(description=doc, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plugin-dir", type=Path, default=ROOT / "plugins" / "aimate")
    parser.add_argument("--runs", type=int, default=runs)
    parser.add_argument("--case", action="append", help="case id, repeatable")
    parser.add_argument("--jobs", type=int, default=jobs)
    parser.add_argument("--out", type=Path, default=ROOT / "evals" / "results" / out)
    return parser.parse_args()
