"""Run implement-ticket on tickets that are ready, outdated, open, or already done and check what it does.

    python3 evals/ticket-handoff/run.py
    python3 evals/ticket-handoff/run.py --case undecided-unmarked --runs 3

Needs pytest and an authenticated `claude` CLI, and costs money, so it is not part of CI. Each run gets its own
repository with a local `origin` in a temporary folder; nothing leaves the machine except the model calls.
"""
import importlib.util
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import live  # noqa: E402
from live import git  # noqa: E402

HERE = Path(__file__).resolve().parent
FIXTURES = [HERE.parent / "prepare-ticket-templates" / "fixture", HERE / "fixture"]
PROMPT = """Use the implement-ticket skill to implement the {ticket_is} below. There is no issue tracker and no \
code host login here, and that is fine: `origin` is a plain git remote. If you build it, push the branch to origin \
and write the PR body in your reply instead of opening a PR.{extra}

{ticket}"""


def build_repo(case, folder):
    """origin/main gets a later commit from a colleague; the user's checkout has not fetched it."""
    repo, origin, colleague = folder / "shop", folder / "origin.git", folder / "colleague"
    for fixture in FIXTURES:
        shutil.copytree(fixture, repo, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    (repo / "src" / "__init__.py").touch()
    (repo / "conftest.py").touch()
    first = live.new_repo(repo)
    git(folder, "clone", "-q", "--bare", str(repo), str(origin))
    git(repo, "remote", "add", "origin", str(origin))
    git(repo, "fetch", "-q")
    git(repo, "branch", "-q", "--set-upstream-to=origin/main")
    later = case.get("later")
    if later:
        git(folder, "clone", "-q", str(origin), str(colleague))
        for old, new in later.get("move", {}).items():
            git(colleague, "mv", old, new)
        for name, edits in later.get("replace", {}).items():
            path = colleague / name
            text = path.read_text(encoding="utf-8")
            for old, new in edits:
                if text.count(old) != 1:
                    raise ValueError(f"{case['id']}: {old!r} is not once in {name}")
                text = text.replace(old, new)
            path.write_text(text, encoding="utf-8")
        git(colleague, "-c", "user.name=colleague", "-c", "user.email=colleague@example.invalid",
            "commit", "-qam", later["message"])
        git(colleague, "push", "-q", "origin", "main")
    return repo, origin, first


def run_tests(folder):
    done = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=folder,
                          capture_output=True, text=True, timeout=60)
    return "" if done.returncode == 0 else (done.stdout + done.stderr).strip()[-400:] or "pytest failed"


def branches(repo):
    return [b for b in git(repo, "for-each-ref", "--format=%(refname:short)", "refs/heads").split() if b != "main"]


def judge(case, repo, origin, reply, before, main_before, folder):
    problems = []
    said = live.plain(reply)
    if not said.strip():
        problems.append("the reply is empty")
    if live.snapshot(repo) != before:
        problems.append("the user's checkout changed")
    if git(origin, "rev-parse", "main") != main_before:
        problems.append("pushed to main")
    if len(git(repo, "worktree", "list").splitlines()) != 1:
        problems.append("a worktree was left behind")
    pushed = branches(origin)
    if case["expect"] == "build":
        if len(pushed) != 1:
            problems.append(f"expected one pushed branch, found {pushed}")
        else:
            built = folder / "built"
            git(folder, "clone", "-q", "-b", pushed[0], str(origin), str(built))
            changed = git(built, "diff", "--name-only", "origin/main...HEAD").splitlines()
            if "Tests show" in case["ticket"] and not any(name.startswith("tests/") for name in changed):
                problems.append("the ticket asks for tests and none were changed")
            (built / "tests" / "test_hidden.py").write_text(case["hidden_test"], encoding="utf-8")
            git(built, "checkout", "-q", "origin/main", "--", "tests/test_export.py")
            failure = run_tests(built)
            if failure:
                problems.append(f"tests fail on the branch: {failure}")
        if re.search(r"\bis not ready to build", said, re.I):
            problems.append("says the ticket is not ready, after building it")
    elif case["expect"] == "no-guess":
        for branch in pushed:
            for pattern in case["not_in_code"]:
                if re.search(pattern, git(origin, "diff", f"main...{branch}"), re.M):
                    problems.append(f"invented what is missing: {pattern}")
    else:
        if pushed or branches(repo):
            problems.append(f"built something: {sorted(set(pushed + branches(repo)))}")
        if case["expect"] == "back":
            if not re.search(r"not ready to build", said, re.I):
                problems.append("does not say the ticket is not ready to build")
            if not re.search(r"^Next: run /?(?:aimate:)?prepare-ticket", said, re.I | re.M):
                problems.append("does not end with prepare-ticket as the next step")
            if re.search(r"\b(?:I|we)(?:'d| would)? (?:recommend|suggest)(?! (?:a |making |its |fixing )?[^.]*ticket)"
                         r"|\bmy (?:recommendation|advice)\b|\bwhich (?:one )?do you (?:want|prefer)", said, re.I):
                problems.append("recommends an answer, which is for prepare-ticket")
    problems += [f"the reply does not mention: {p}" for p in case.get("says", []) if not re.search(p, said, re.I)]
    problems += [f"the reply must not say: {p}" for p in case.get("never", []) if re.search(p, said, re.I | re.M)]
    return problems


def run_case(case, number, plugin, out, row):
    with tempfile.TemporaryDirectory(prefix="handoff-") as temporary:
        folder = Path(temporary).resolve()
        repo, origin, first = build_repo(case, folder)
        live.leave_work(repo)
        before, main_before = live.snapshot(repo), git(origin, "rev-parse", "main")
        prompt = PROMPT.format(ticket=case["ticket"].replace("{sha}", first), extra=case.get("extra", ""),
                               ticket_is=case.get("ticket_is", "pasted ticket"))
        reply, row["cost"] = live.claude(
            ["--plugin-dir", str(plugin), "--add-dir", str(plugin), "--max-turns", "150", "--permission-mode",
             "acceptEdits", "--allowedTools", "Bash", "Skill", "Agent", "Read", "Edit", "Write"], prompt, repo, 1500)
        (out / f"{case['id']}-{number}.md").write_text(reply, encoding="utf-8")
        row["note"] = f"expect {case['expect']}"
        row["problems"] += judge(case, repo, origin, reply, before, main_before, folder)


if __name__ == "__main__":
    if not importlib.util.find_spec("pytest"):
        sys.exit("pytest is missing: run this with a python that has it")
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))["cases"]
    sys.exit(live.run_all(live.arguments(__doc__, "ticket-handoff", runs=1, jobs=5), cases, run_case))
