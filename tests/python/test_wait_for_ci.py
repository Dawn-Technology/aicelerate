"""fix-ci's wait script: every state it can report, with a gh and glab that give fixed answers."""
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from support import ROOT

SCRIPT = ROOT / "plugins/aimate/skills/fix-ci/scripts/wait-for-ci.sh"
SHA, OTHER = "a" * 40, "b" * 40
GH = """#!/bin/sh
case "$2" in
  view) cat "$ANSWERS/view" ;;
  checks) [ -f "$ANSWERS/checks" ] && cat "$ANSWERS/checks" || { cat "$ANSWERS/error" >&2; exit 1; } ;;
esac
"""
GLAB = """#!/bin/sh
for last; do :; done
case "$last" in
  */jobs*) cat "$ANSWERS/jobs" ;;
  */bridges*) echo "[]" ;;
  *) cat "$ANSWERS/mr" ;;
esac
"""


@unittest.skipUnless(shutil.which("jq") and shutil.which("bash"), "needs jq and bash")
class WaitForCi(unittest.TestCase):
    def wait(self, provider, answers, *extra):
        with tempfile.TemporaryDirectory() as folder:
            for name, text in {"gh": GH, "glab": GLAB}.items():
                (Path(folder) / name).write_text(text)
                (Path(folder) / name).chmod(0o755)
            for name, value in answers.items():
                (Path(folder) / name).write_text(value if isinstance(value, str) else json.dumps(value))
            done = subprocess.run(
                ["bash", str(SCRIPT), "--provider", provider, "--repo", "acme/shop", "--pr", "1", "--sha", SHA,
                 "--interval", "0", "--timeout", "1", "--appear-timeout", "0", *extra],
                env={**os.environ, "ANSWERS": folder, "PATH": f"{folder}{os.pathsep}{os.environ['PATH']}"},
                capture_output=True, text=True, timeout=30)
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)["state"]

    def github(self, *buckets, head=SHA, state="OPEN", error="", timeout="1"):
        answers = {"view": {"headRefOid": head, "state": state}, "error": error}
        if buckets:
            answers["checks"] = [{"name": f"c{i}", "bucket": b, "link": ""} for i, b in enumerate(buckets)]
        return self.wait("github", answers, "--timeout", timeout)

    def test_github_states(self):
        self.assertEqual(self.github("pass", "skipping"), "green")
        self.assertEqual(self.github("pass", "fail"), "red")
        self.assertEqual(self.github("pass", "cancel"), "red")
        self.assertEqual(self.github("pass", "pending"), "timeout")
        self.assertEqual(self.github("fail", "pending"), "timeout")
        self.assertEqual(self.github("pass", head=OTHER), "head-moved")
        self.assertEqual(self.github("pass", state="MERGED"), "closed")
        self.assertEqual(self.github(error="no checks reported on the 'x' branch"), "no-ci")

    def test_an_unknown_state_is_never_green(self):
        self.assertEqual(self.github("pass", "something-new"), "timeout")

    def test_a_provider_that_cannot_be_read_is_an_error_and_not_no_ci(self):
        self.assertEqual(self.github(error="HTTP 401: Bad credentials", timeout="5"), "error")

    def gitlab(self, job, pipeline="success", number=7, sha=SHA, ref="feat-x", after=None, allow_failure=False):
        answers = {"mr": {"state": "opened", "sha": SHA, "head_pipeline": {
                       "id": number, "sha": sha, "ref": ref, "status": pipeline, "web_url": ""}},
                   "jobs": [{"id": 1, "name": "j", "stage": "s", "status": job, "allow_failure": allow_failure,
                             "web_url": ""}]}
        return self.wait("gitlab", answers, *(["--after-id", str(after)] if after is not None else []))

    def test_gitlab_states(self):
        self.assertEqual(self.gitlab("success"), "green")
        self.assertEqual(self.gitlab("failed", "failed"), "red")
        self.assertEqual(self.gitlab("failed", "success", allow_failure=True), "green")
        self.assertEqual(self.gitlab("running", "running"), "timeout")
        self.assertEqual(self.gitlab("success", sha=OTHER), "no-ci")

    def test_an_old_merged_results_pipeline_needs_the_id_from_before_the_push(self):
        old = {"sha": OTHER, "ref": "refs/merge-requests/1/merge"}
        self.assertEqual(self.gitlab("success", **old), "green")  # why callers must pass the id after a push
        self.assertEqual(self.gitlab("success", after=7, **old), "no-ci")


if __name__ == "__main__":
    unittest.main()
