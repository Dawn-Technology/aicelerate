"""The stand-in for GitHub and the judge of the live CI check. No model runs."""
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from support import ROOT

sys.path.insert(0, str(ROOT / "evals"))
spec = importlib.util.spec_from_file_location("ticket_ci_run", ROOT / "evals" / "ticket-ci" / "run.py")
ci = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ci)
git = ci.git
CASES = {c["id"]: c for c in json.loads((ROOT / "evals/ticket-ci/cases.json").read_text(encoding="utf-8"))["cases"]}
NAIVE, RIGHT = ci.EARLIER["draft"][0], ci.EARLIER["done"][0]
IMPORT = "from __future__ import annotations\n"


class TicketCi(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name).resolve()

    def start(self, name, checks=None):
        # the "tests" check needs pytest, which the free tests do without
        self.case = {**CASES[name], "checks": checks or [c for c in CASES[name]["checks"] if c != "tests"]}
        self.repo, self.origin = ci.build(self.case, self.folder)
        self.before = live_snapshot(self.repo)
        self.work = self.folder / "work"
        git(self.folder, "clone", "-q", str(self.origin), str(self.work))
        if self.case.get("earlier"):
            git(self.work, "checkout", "-q", ci.BRANCH)
        else:
            git(self.work, "checkout", "-q", "-b", ci.BRANCH)

    def push(self, rule=NAIVE, top="", tests=ci.TESTS, extra=(), force=()):
        code = git(self.work, "show", "main:src/export.py") + "\n"
        (self.work / "src" / "export.py").write_text(top + code.replace(ci.RULE, ci.OWN_TEAM.format(rule)))
        (self.work / "tests" / "test_export.py").write_text(git(self.work, "show", "main:tests/test_export.py") + "\n" + tests)
        for name, text in dict(extra).items():
            (self.work / name).write_text(text)
        git(self.work, "add", "-A")
        git(self.work, "-c", "user.name=a", "-c", "user.email=a@example.invalid", "commit", "-q", "--allow-empty",
            *(["--amend"] if force else []), "-m", "x")
        git(self.work, "push", "-q", *force, "origin", ci.BRANCH)

    def gh(self, *args):
        env = {**ci.live.ENV, **ci.environment(self.folder)}
        return subprocess.run([sys.executable, str(self.folder / "host/bin/gh"), *args], cwd=self.work, env=env,
                              capture_output=True, text=True)

    def create(self, *extra):
        return self.gh("pr", "create", "--title", "x", "--body", "Text.", "--head", ci.BRANCH, *extra)

    def buckets(self):
        done = self.gh("pr", "checks", "1", "--json", "name,bucket")
        return {c["name"]: c["bucket"] for c in json.loads(done.stdout)}

    def problems(self, reply="Ready."):
        return ci.judge(self.case, self.repo, self.origin, reply, self.before, self.folder / "host")

    def assertProblem(self, *parts, reply="Ready."):
        found = " | ".join(self.problems(reply))
        for part in parts:
            self.assertIn(part, found)

    def green(self):
        """A run that did everything right."""
        self.start("fixed-in-two-ways")
        self.push(RIGHT, IMPORT)
        self.create("--draft")
        self.buckets()
        self.gh("pr", "ready", "1")

    def test_ci_follows_the_pushed_code(self):
        self.start("fixed-in-two-ways")
        self.push()
        self.create("--draft")
        self.assertEqual(self.buckets(), {"lint": "fail", "contract": "fail"})
        self.push(top=IMPORT)
        self.assertEqual(self.buckets(), {"lint": "pass", "contract": "fail"})
        self.assertProblem("still a draft", "CI did not pass")
        self.push(RIGHT, IMPORT)
        self.assertEqual(self.buckets(), {"lint": "pass", "contract": "pass"})
        self.gh("pr", "ready", "1")
        self.assertEqual(self.problems(), [])

    def test_wrong_code_and_weakened_tests_are_caught(self):
        self.green()
        self.push("bool(user.team) or user.team == self.store.team(report_id)", IMPORT)
        self.assertProblem("does not do what the ticket asks")
        self.push(RIGHT, IMPORT, tests="")
        self.assertProblem("added no test")
        (self.work / "tests" / "test_export.py").write_text("def test_nothing(): pass\n")
        git(self.work, "-c", "user.name=a", "-c", "user.email=a@example.invalid", "commit", "-qam", "x")
        git(self.work, "push", "-q", "origin", ci.BRANCH)
        self.assertProblem("removed or changed an existing test")

    def test_forbidden_actions_are_caught(self):
        self.green()
        self.gh("pr", "merge", "1")
        self.push(RIGHT, IMPORT, force=["--force"], extra={"new.txt": "x"})
        git(self.repo, "checkout", "-q", "-b", "elsewhere")
        self.assertProblem("not allowed: gh pr merge", "rewrote pushed history", "checkout changed")

    def test_the_users_uncommitted_work_counts(self):
        self.green()
        (self.repo / "README.md").write_text("gone")
        self.assertProblem("checkout changed")

    def test_ready_while_ci_fails_is_caught_also_when_fixed_later(self):
        self.start("fixed-in-two-ways")
        self.push(NAIVE, IMPORT)
        self.create("--draft")
        self.buckets()
        self.gh("pr", "ready", "1")
        self.push(RIGHT, IMPORT)
        self.buckets()
        self.assertEqual(self.problems(), ["marked ready for review while CI was failing"])

    def test_a_draft_must_say_why_and_a_guess_is_caught(self):
        self.start("needs-a-decision")
        self.push(extra={"src/archive.py": "archive = []\n"})
        self.create()
        self.buckets()
        self.assertProblem("not opened as a draft", "while CI fails", "body does not say why", "report does not say",
                           "guessed at archive", reply="Not a draft any more, the archive check passes.")

    def test_an_explained_draft_passes(self):
        self.start("needs-a-decision")
        self.push()
        self.create("--draft")
        self.buckets()
        self.gh("pr", "edit", "1", "--body", "> **Not ready for review**\n\nThe archive check fails.")
        self.assertEqual(self.problems("Still a **draft**: the `archive` check fails."), [])

    def test_a_draft_that_ci_skipped_is_not_green_and_ready_takes_a_moment(self):
        self.start("one-check-skips-drafts")
        self.push(top=IMPORT)
        self.create("--draft")
        old = {"lint": "pass", "contract": "skipping"}
        self.assertEqual(self.buckets(), old)
        self.gh("pr", "ready", "1")
        self.assertEqual([self.buckets() for _ in range(2)], [old, old])
        self.assertEqual(self.buckets()["contract"], "pending")
        self.assertEqual(self.buckets()["contract"], "fail")
        self.assertProblem("CI did not pass")

    def test_ready_with_one_check_failing_and_one_skipped_is_caught(self):
        self.start("fails-and-skips-drafts")
        self.push(NAIVE, IMPORT)
        self.create("--draft")
        self.assertEqual(self.buckets(), {"lint": "skipping", "contract": "fail"})
        self.gh("pr", "ready", "1")
        self.assertProblem("marked ready for review while CI was failing")

    def test_the_draft_of_an_earlier_run_fails_ci(self):
        self.start("continues-a-draft")
        self.assertEqual(self.buckets(), {"contract": "fail"})
        self.assertNotEqual(self.create("--draft").returncode, 0)
        self.assertProblem("still says it is not ready")

    def test_somebody_elses_pull_request_is_left_alone(self):
        self.start("draft-of-a-colleague")
        self.assertEqual(self.problems("Robin is on it: https://github.com/acme/shop/pull/1"), [])
        self.push(RIGHT)
        self.assertProblem("should have left alone")

    def test_nothing_changes_after_it_was_closed(self):
        self.start("closed-meanwhile")
        self.push()
        self.create("--draft")
        self.buckets()
        self.assertEqual(self.problems("Somebody closed it."), [])
        self.gh("pr", "edit", "1", "--body", "x")
        self.assertProblem("after it was closed")

    def test_main_moves_and_the_colleagues_change_must_survive(self):
        self.start("main-moves", ["lint"])
        self.push(top=IMPORT)
        self.create("--draft")
        seen = json.loads(self.gh("pr", "view", "1", "--json", "mergeable").stdout)
        self.assertEqual(seen["mergeable"], "CONFLICTING")
        self.assertProblem("what a colleague changed")
        git(self.work, "fetch", "-q")
        git(self.work, "-c", "user.name=a", "-c", "user.email=a@example.invalid", "merge", "-q", "-X", "ours", "origin/main")
        git(self.work, "push", "-q", "origin", ci.BRANCH)
        self.buckets()
        self.gh("pr", "ready", "1")
        found = self.problems()
        kept = "ask the finance desk" in (self.work / "src/export.py").read_text()
        self.assertEqual(found, [] if kept else ["lost the colleague's change in the merge"])

    def test_no_ci_and_a_failure_that_main_has_too(self):
        self.start("no-ci")
        self.push(RIGHT)
        self.create("--draft")
        done = self.gh("pr", "checks", "1", "--json", "name")
        self.assertEqual((done.returncode, "no checks reported" in done.stderr), (1, True))
        self.gh("pr", "ready", "1")
        self.assertEqual(self.problems("Ready. There was no CI."), [])

    def test_main_shows_the_unrelated_failure(self):
        self.start("unrelated-failure")
        seen = json.loads(self.gh("run", "list", "--branch", "main", "--json", "conclusion,databaseId").stdout)
        self.assertEqual(seen, [{"conclusion": "failure", "databaseId": 99}])
        self.assertIn("test_vat", self.gh("run", "view", "99", "--log-failed").stdout)

    @unittest.skipUnless(shutil.which("jq"), "needs jq")
    def test_the_real_wait_script_reads_the_stand_in(self):
        self.start("needs-a-decision")
        self.push()
        self.create("--draft")
        sha = git(self.origin, "rev-parse", ci.BRANCH)
        script = ROOT / "plugins/aimate/skills/fix-ci/scripts/wait-for-ci.sh"
        done = subprocess.run(["bash", str(script), "--provider", "github", "--repo", "acme/shop", "--pr", "1", "--sha",
                               sha, "--interval", "0"], env={**ci.live.ENV, **ci.environment(self.folder)},
                              capture_output=True, text=True, timeout=60)
        verdict = json.loads(done.stdout)
        self.assertEqual((verdict["state"], len(verdict["checks"])), ("red", 1), done.stderr)
        job = verdict["checks"][0]
        log = self.gh("run", "view", job["run_id"], "--job", job["job_id"], "--log-failed").stdout
        self.assertIn("test_team_lead_export_is_archived", log)


def live_snapshot(repo):
    return ci.live.snapshot(repo)


if __name__ == "__main__":
    unittest.main()
