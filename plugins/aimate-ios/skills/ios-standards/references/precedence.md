# Policy Precedence

Apply rules in this order:

1. Explicit instruction in the current request.
2. Project instructions, accepted ADRs, and project-local skills.
3. Xcode project/workspace, package, deployment-target, and toolchain constraints.
4. Strong evidence from the repository's established design.
5. Company iOS policy.
6. General Apple-platform guidance.

Project instructions are every instruction file the repository keeps for agents: `AGENTS.md`, `CLAUDE.md`, `.github/copilot-instructions.md`, and `.github/instructions/*.instructions.md`. They rank together; when they contradict each other, report it and follow the more specific one. When none exists, read `README.md` and `CONTRIBUTING.md` (and docs they link to) for build, test, localization, and architecture rules, and say those were the only source.

## Reading References

If a reference a skill names cannot be read, retry with another file-reading tool. If it still fails, name it in the skill's report and do not apply its rules from memory.

## Checking Project Instructions

Check every location above with a file listing, never from memory, and read each file that exists; name the files read in the report. When none exists, say "No project instructions" and name the evidence used instead. Report every place where they disagree with the project files or this machine, such as deployment targets, Xcode paths, or simulator names.

Project-local skills rank with project instructions. Check `.agents/skills/`, `.claude/skills/`, and `skills-lock.json` with a file listing before reporting "none found", and say for each skill whether it was used and why.

## Conflicts

An older local convention does not automatically beat a current explicit decision. Resolve contradictions by evidence and scope.

When company policy is not followed, report:

- the policy;
- the project instruction or evidence that outranks it;
- the choice made for this task;
- a safe incremental alignment when one directly serves the request.

Do not turn an unrelated feature or review into a migration proposal. Raise a separate recommendation only when the existing design causes a concrete correctness, safety, testing, or change-cost problem.
