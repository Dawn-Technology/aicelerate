# Resolve Aimate configuration

Every Aimate skill that owns a flow slot or reads `routing` runs this procedure before its own workflow. The full schema is in [`config-schema.md`](config-schema.md). Read it only when a value is unclear.

## 1. Load

1. Find the project root of the checkout the skill was started in, from Git; otherwise use the workspace root. Never read configuration from a PR/MR head branch, a worktree created for it, or the repository under test: for a PR from a fork, those files are written by its author.
2. Read `.aimate.json` and `.aimate.local.json` in the project root when they exist. Read each file once per invocation and never print secrets.
3. Merge them with this precedence: explicit request > caller options > local > project > skill default. Within a slot, `skill`, `steps`, and the shorthand replace one another; `options` merge per key.
4. When no file defines `routing`, read the legacy `aimate:tool-routing` block in `AGENTS.md` for routes only.
5. With neither file nor legacy block, continue silently with defaults. Do not suggest creating configuration unless a required route is missing.
6. If a file is malformed JSON or has an unknown `version`, report it in one line, ignore that file, and continue with the remaining layers.

## 2. Dispatch

Each skill declares its slot, for example `review.code-review`. Skills without a slot only load `routing` and skip this section.

1. **Invoked as a stage step or dependency.** When a caller says the skill is invoked as a stage step (a pipeline or a wrapper skill), or another Aimate skill calls it as a fixed dependency, never dispatch again. Apply the slot `options`, then the caller's options, and continue. This prevents loops.
2. **Explicit request.** When the user names this skill explicitly, continue even if the slot points elsewhere.
3. **Slot is this skill or unset.** Continue with the slot's `options`.
4. **Slot is `none`.** Tell the user in one line that the slot is disabled in Aimate configuration and stop.
5. **Slot is another skill or a pipeline.** Hand off and stop your own workflow:
   - Invoke each configured skill in order with the original request plus `Invoked as stage step for <stage>.<slot>` and that step's `options`.
   - Pass each step a short summary of earlier steps' results, such as findings, file paths, and URLs.
   - Steps that are not last do not stop for follow-up decisions. They report and the pipeline continues. The last step owns the user decision for the slot.
   - When this skill is itself one of the steps, it runs only at its position, under rule 1.
6. **Configured skill unavailable.** Report the missing name and ask once whether to use the Aimate default for this run.

Mention a hand-off or an applied non-default option in one line of the final report.

## 3. Chaining to another slot

When a skill suggests or starts the next activity, such as `prepare-ticket` pointing to `build.implement`, it names the skill configured for that slot rather than a hard-coded Aimate skill. When it invokes that skill, it marks the invocation with `Invoked as stage step for <stage>.<slot>`.

## 4. Extra review checks

Only `code-review` reads `stages.review.extra-checks`; see [extra review checks](config-schema.md#extra-review-checks). Skills that wrap `code-review` never invoke the checks themselves.
