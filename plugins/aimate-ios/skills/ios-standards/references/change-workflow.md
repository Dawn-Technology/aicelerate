# Change Workflow

Read before planning or making changes in a skill that changes code only after the developer approves a plan (`fix-localization-ios`, `raise-minimum-ios`). Each skill defines its own scan, plan sections, and change rules; this file holds what they share.

## Plan and Approve

Present the plan and stop. Open with a summary a developer can decide from, at most about ten lines:

- what will change, and where;
- per category or step, one line with the number of items or places, and an example where it helps;
- risks, open questions, and decisions only the team can make;
- your recommended selection and the base branch.

Then give the skill's own detail sections, numbered for selection, and always these:

- `Not changed`: what is left alone and why.
- `Verification`: the builds and test plans to run, and their known limits.
- `Branch`: the branch name to create and its base, as a branch and a commit. Propose the project's integration branch (for example `develop` or `main`), not an unrelated feature branch, and ask when unsure. Use the remote-tracking branch (`origin/develop`) when the local one is behind it, and say when the base commit differs from the one the scan ran on.

Ask the developer to choose: everything, selected numbers or items, or stop. Change nothing until they answer. When they stop, or asked only for a scan, the plan is the result.

## Execute

1. Require a clean working tree, apart from the skill's own untracked report or plan; if it is not clean, stop and say so. Create the branch from the confirmed base commit with `git switch --no-track -c <branch> <base>`, so a later `git push` cannot target the integration branch. Never commit or push.
2. When the skill compares before and after (it says so), build and test the unchanged code first, as Baseline in `tooling.md` describes, and save the warnings and results. A skill that does not compare proves that a test failure already existed by building the base as `tooling.md` describes, only when a test fails.
3. Change only what was approved. When a build failure, warning, or item needs a change outside the approved items, stop and ask, describing the change and why it is needed.
4. Before the final build, go through every approved item and confirm in the working tree that it is done. For each item that is not, say why and how to fix it; apply that fix when it stays within the approval, otherwise ask as in step 3. Then check `git status` and `git diff --stat`: every changed file belongs to an approved item, or is reported.
5. Build the affected schemes with the `tooling.md` route, and run the tests that cover the changed code.

## Report

End with these sections, plus the skill's own:

- `Changes`: per category or step, every approved item with its status (done, done after the check in step 4, or not done) and the files.
- `Not changed`: every approved item that is not done, with the reason, the suggested fix, and what is needed to apply it; then what was left out of the plan, and open questions.
- `Verification`: build and test results (before and after, when compared) and what could not be verified.
- `Git`: the branch, that nothing is committed, and the number of changed files.
