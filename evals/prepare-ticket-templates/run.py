"""Run prepare-ticket on the template cases with a real agent and check what it writes.

    python3 evals/prepare-ticket-templates/run.py --runs 3
    python3 evals/prepare-ticket-templates/run.py --plugin-dir /path/to/other/version --runs 1

Needs an authenticated `claude` CLI and costs money, so it is not part of CI. Each run gets a fresh copy
of fixture/ in a temporary folder. A second model that sees only the opening, not the ticket or the
expected answer, names the kind it was written as.
"""
import json
import re
import shutil
import sys
import tempfile
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parents[1])]
import check  # noqa: E402
import live  # noqa: E402

HERE = Path(__file__).resolve().parent
PROMPT = """Use the prepare-ticket skill on the pasted ticket below and rewrite it. I am the owner and I decide, \
except where the ticket names someone else. I cannot answer questions now, so finish with what is known. \
Also save the description, exactly as it would go into the tracker and without the title, as description.md \
in the current folder.

{ticket}"""
JUDGE = """Below is the opening of a work ticket. Which kind of ticket is it written as?
- feature: it presents something new a person will be able to do
- bug: it presents something that does not work as promised, and how to see it fail and see it fixed
- change: it presents something outdated or wrong in how things are set up, what is true afterwards, and what stays the same
- question: it answers a question; nothing is to be built
Reply with one word: feature, bug, change or question.

{opening}"""


def run_case(case, number, plugin, out, row):
    with tempfile.TemporaryDirectory(prefix="template-") as temporary:
        folder = Path(temporary).resolve()
        shutil.copytree(HERE / "fixture", folder, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__"))
        commit = live.new_repo(folder)
        reply, row["cost"] = live.claude(
            ["--plugin-dir", str(plugin), "--add-dir", str(plugin), "--max-turns", "40", "--permission-mode",
             "acceptEdits", "--allowedTools", "Bash(git:*)", "Bash(wc:*)", "Skill", "Agent"],
            PROMPT.format(ticket=case["ticket"]), folder, 420)
        (out / f"{case['id']}-{number}.reply.md").write_text(reply, encoding="utf-8")
        saved = folder / "description.md"
        text = saved.read_text(encoding="utf-8") if saved.exists() else ""
        (out / f"{case['id']}-{number}.md").write_text(text, encoding="utf-8")
        if not text.strip():
            row["problems"].append("no description was saved")
            return
        options = {k: case[k] for k in ("language", "blocked", "code_names", "keep", "never", "manual", "open_about") if k in case}
        row["problems"] += check.check(text, case["kind"], commit=commit, **options)
        row["problems"] += check.check_call(reply, case["result"])
        if case["kind"] != "question":
            row["problems"] += check.check_title(reply, case.get("code_names", ()))
        row["problems"] += [f"repeats what must stay secret: {s}" for s in case.get("secret", []) if s in reply + text]
        row["problems"] += [f"the reply does not mention: {p}" for p in case.get("says", []) if not re.search(p, reply, re.I)]
        extra = [n for n in live.git(folder, "ls-files", "--others").splitlines() if n != "description.md"]
        if extra or live.git(folder, "status", "--short", "-uno") or live.git(folder, "rev-parse", "--short", "HEAD") != commit:
            row["problems"].append(f"changed the repository: {extra}")
        row.update(check.measure(text, case["language"]))
        opening = check.split_sections(text)[0] or text[:1200]
        named, cost = live.claude(["--model", "haiku", "--tools", ""], JUDGE.format(opening=opening), folder, 120)
        row["cost"] += cost
        read_as = re.sub(r"[^a-z]", "", named.lower())
        if read_as != case["kind"]:
            row["problems"].append(f"a reader takes it for a {read_as}")
        row["note"] = f"read as {read_as}, {row['words_before_changes']} words before the requirements"


if __name__ == "__main__":
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))["cases"]
    sys.exit(live.run_all(live.arguments(__doc__, "prepare-ticket-templates", runs=3, jobs=6), cases, run_case))
