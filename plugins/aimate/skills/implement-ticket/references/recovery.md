# When a run does not go straight through

For [`implement-ticket`](../SKILL.md): picking up an earlier branch in stage 4, and CI that fails in stage 8.

## An earlier branch

Continue on it only when every commit that is not on `$BASE` is under the user's own git identity and it has
no merged or closed PR/MR. Otherwise leave it alone and take another branch name.

To continue: read its commits, `git worktree add "$WT" <branch>`, bring it up to date with `origin/<branch>`
when that exists, and merge `$BASE` into it. An interrupted run may also have left the worktree itself:
continue there, unless that run is still going.

## Going back to Build

Take the failing check, its message and its cause from the `fix-ci` report. Fix the cause under the stage 5
rules, run stage 6 on the new commits, push as in stage 7, and start stage 8 again. For a merge conflict,
fetch and merge the base in the worktree. Without a readable log, reproduce the check; if you cannot, stop as a draft.

The rule in stage 8 holds: fix the code, not the check.

- When the fix would change what was agreed, it is an open point: stop as a draft and
  [send it back](../SKILL.md#sending-it-back).
- **Know when to stop.** A try made progress when a failure it was meant to fix is gone and no failure fixed
  earlier is back. Stop after two tries in a row without progress, or after five tries in all.

## Stopping as a draft

Leave the PR/MR open as a draft, and set it back to draft if you had marked it ready. Open its body with a
section "Not ready for review": which check fails and with what message, or what else is open; what you
tried; and the most likely cause. Remove that section when a later run gets CI to pass.
