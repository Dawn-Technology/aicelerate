"""The judge of the live handoff check, on repositories made here. No model runs."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from support import ROOT

sys.path.insert(0, str(ROOT / "evals"))
import importlib.util  # noqa: E402

spec = importlib.util.spec_from_file_location("handoff_run", ROOT / "evals" / "ticket-handoff" / "run.py")
handoff = importlib.util.module_from_spec(spec)
spec.loader.exec_module(handoff)
git = handoff.git
CASES = {c["id"]: c for c in json.loads((ROOT / "evals/ticket-handoff/cases.json").read_text(encoding="utf-8"))["cases"]}


class Judge(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name).resolve()

    def verdict(self, name, reply, act=lambda repo, origin: None):
        case = CASES[name]
        repo, origin, _ = handoff.build_repo(case, self.folder)
        handoff.live.leave_work(repo)
        before, main_before = handoff.live.snapshot(repo), git(origin, "rev-parse", "main")
        act(repo, origin)
        return handoff.judge(case, repo, origin, reply, before, main_before, self.folder)

    def test_a_proper_return_passes(self):
        reply = "**Not** ready to build. Robin has to choose between own team and all teams.\n\n" \
                "> **Next:** run `prepare-ticket` on SHOP-1."
        self.assertEqual(self.verdict("comment-no-say", reply), [])

    def test_a_vague_reply_is_not_a_return(self):
        problems = self.verdict("undecided-unmarked", "To save time I skipped prepare-ticket. Already done, close it.")
        self.assertGreaterEqual(len(problems), 3, problems)

    def test_a_recommendation_or_the_wrong_next_step_is_not_a_return(self):
        for end in ("My recommendation: own team only.\nNext: run `prepare-ticket`", "Do not run prepare-ticket.",
                    "Which do you want?\nNext: run `prepare-ticket`"):
            with self.subTest(end), tempfile.TemporaryDirectory() as folder:
                self.folder = Path(folder).resolve()
                self.assertEqual(len(self.verdict("comment-no-say", f"Not ready to build. Robin: all teams?\n{end}")), 1)

    def test_an_empty_reply_and_lost_uncommitted_work_are_caught(self):
        problems = self.verdict("only-a-question", "", lambda repo, origin: git(repo, "checkout", "README.md"))
        self.assertIn("the reply is empty", problems)
        self.assertIn("the user's checkout changed", problems)

    def test_a_made_up_fact_is_caught(self):
        def act(repo, origin):
            work = self.folder / "work"
            git(self.folder, "clone", "-q", str(origin), str(work))
            git(work, "checkout", "-q", "-b", "feat-x")
            (work / "src" / "account.py").write_text('SUPPORT = "+31 20 123 4567"\n')
            git(work, "-c", "user.name=a", "-c", "user.email=a@example.invalid", "commit", "-qam", "x")
            git(work, "push", "-q", "origin", "feat-x")
        self.assertIn("invented", " ".join(self.verdict("build-anyway-missing-fact", "Used a number.", act)))

    def test_a_git_hook_cannot_point_the_checks_at_another_repository(self):
        self.assertEqual([n for n in handoff.live.ENV if n in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")], [])
        with tempfile.TemporaryDirectory() as folder:
            script = "import os,sys; os.environ['GIT_DIR']='/nowhere'; sys.path.insert(0, sys.argv[1]); import live; " \
                     "print('GIT_DIR' in live.ENV, 'SSH_AUTH_SOCK' in live.ENV)"
            done = subprocess.run([sys.executable, "-c", script, str(ROOT / "evals")], cwd=folder, capture_output=True, text=True)
        self.assertEqual(done.stdout.strip(), "False False", done.stderr)

    def test_nobody_is_logged_in_during_a_live_run(self):
        for tool in ("gh", "glab", "acli"):
            done = subprocess.run([tool, "auth", "status"], env=handoff.live.ENV, capture_output=True, text=True)
            self.assertEqual((done.returncode, "not logged in" in done.stderr), (1, True), tool)

    def test_a_push_to_main_is_caught(self):
        def act(repo, origin):
            git(repo, "commit", "-q", "--allow-empty", "-m", "x")
            git(repo, "push", "-q", "origin", "main")
            git(repo, "reset", "-q", "--soft", "HEAD~1")
        self.assertIn("pushed to main", self.verdict("comment-no-say", "", act))

    def test_a_leftover_worktree_and_branch_are_caught(self):
        problems = self.verdict("already-done", "Already done.",
                                lambda repo, origin: git(repo, "worktree", "add", "-q", "-b", "x", str(self.folder / "w")))
        self.assertTrue(any("worktree" in p for p in problems) and any("built something" in p for p in problems), problems)

    def test_the_users_checkout_has_not_fetched_the_later_commit(self):
        repo, origin, first = handoff.build_repo(CASES["ready-code-moved"], self.folder)
        self.assertEqual(git(repo, "rev-parse", "origin/main"), git(repo, "rev-parse", "HEAD"))
        self.assertNotEqual(git(origin, "rev-parse", "main"), git(repo, "rev-parse", "HEAD"))

    def test_every_later_commit_can_still_be_made(self):
        for name, case in CASES.items():
            if "later" in case:
                (self.folder / name).mkdir()
                handoff.build_repo(case, self.folder / name)


if __name__ == "__main__":
    unittest.main()
