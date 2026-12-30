# aimate

AI Automation Teamate.

AI Acceleration supporting SDLC — reusable skills for security and accessibility auditing, architecture review, repository workflows, project integration setup, and development planning.

See [release notes](RELEASE_NOTES.md) for changes and migration instructions.

## Compatibility Note

If you have the Superpowers plugin installed, be aware that it can sometimes interfere with skill workflows in this plugin. Superpowers includes generic skills that may trigger unexpectedly and conflict with the more specific workflow instructions used by `aimate`.

If a skill behaves inconsistently, invokes the wrong workflow, or appears to ignore its instructions, first check whether Superpowers was triggered in the workflow. If it was, disable or uninstall the Superpowers plugin and then rerun the skill.

Review workflows depend on other skills bundled in `aimate`. Install the plugin as a whole rather than copying a review skill on its own. These sibling-file references resolve from the referencing skill's directory, not the project's working directory, and stay inside the plugin package. Links and dependency metadata do not automatically load another skill; the workflows explicitly require loading their dependencies through the host's skill mechanism.

## Skills

### `configure-mcp`

> Validate and configure project-specific GitLab, GitHub, Jira/Confluence, Figma, and Sentry integrations through a short wizard.

Detects working official CLIs and existing MCP connections before asking questions. GitLab always uses `glab`; GitHub and Jira store preferred and fallback routes in `AGENTS.md`. The wizard safely merges only the required servers into `.mcp.json` and uses client-specific server names so multiple clients can coexist in one workspace. Also registered as a named agent in Copilot CLI's agent picker (`agents/openai.yaml`).

**Trigger phrases:** "configure MCP", "set up GitLab for this project", "connect Jira", "install the Figma MCP"

---

### `asvs-audit`

> Static OWASP ASVS 5.0 Level 1 security audit with verified, evidence-based findings.

Reads the code and configuration in a repository and checks them against all 70 OWASP ASVS 5.0 Level 1 requirements. It first maps the application's entry points, authentication, data access and deployment files, then two workers on different models evaluate every requirement independently. Before anything reaches the report, the coordinator re-reads every cited line and checks that the code runs in production, is reachable, and is not already protected elsewhere; rejected candidates are listed so a reviewer can see what was ruled out. Each requirement has fixed rules for when it applies and what counts as passing, so two runs on the same commit give the same statuses. The report lists every failing location with a severity, other security issues outside the 70 requirements, and the questions a person must answer for anything the repository cannot show, such as TLS settings at the load balancer. It also runs the package manager's dependency audit, which sends package names and versions, not code, to the registry's advisory service. It does not run the application, so it is not a live penetration test.

**Trigger phrases:** "security audit", "asvs audit", "vulnerability scan", "security compliance review"

---

### `review-architecture`

> Architecture and design-quality review of an existing codebase, aimed at the places that change most.

Starts from the git history instead of reading files at random: a bundled script ranks the most changed files by size, growth and complexity, finds files that keep changing in the same PR, and lists large complex files nobody touches. A second script reads the imports to find dependency cycles, imports that point the wrong way between layers, and framework leaks in the domain. A third reads the package manager files to flag runtimes and frameworks past their end of life, deprecated or abandoned packages, and stale lockfiles. A runtime or main framework past its end of life is rated High, because security fixes stop on that date. The hot spots are then checked against layering, dependency direction, cohesion, SOLID, simplicity, error handling and test safety rules. Every finding cites a `file:line` that was read, names the rule it breaks, and comes with a concrete fix. The report ends with three refactoring milestones that each ship without breaking callers, with before and after code for the first one. Read-only apart from the report it writes to `docs/`. The scripts need only Python 3 and git. The end-of-life lookup sends the product name, such as `nextjs`, to endoflife.date and nothing else from the repo; it can be switched off, and the versions are then listed as not checked. Known vulnerabilities are out of scope: run `asvs-audit` or the package manager's audit command for those.

**Trigger phrases:** "architecture review", "design review", "tech debt assessment", "where is the code hardest to change", "what should we refactor first", "end-of-life check", "dependency health check"

---

### `draft-architecture`

> Draft `docs/architecture/` for a system that already runs: a brownfield inventory with provenance, for an architect to curate into the design.

Reads the repo's IaC and deployment configuration plus redacted runtime exports the user supplies, and drafts the C4 context, container and deployment diagrams with their tables, a glossary, open questions and a baseline ADR, following Dawn's Assured Delivery solution-architecture template where the project has one. Every element cites its source — a file and line, or the command that showed it — and an element without a source is not drawn but becomes an open question. The whole draft is marked proposed: the baseline ADR records the status quo on its date, and nothing is decided until an architect curates the draft and accepts it. Secret values from exports never appear in anything it writes, and exports are never committed. It changes no code and fixes nothing it finds; oddities become open questions for the architect.

**Trigger phrases:** "draft the architecture from this repo", "no architecture docs for this existing system", "inventory what runs", "reverse-engineer the C4 model", "bootstrap docs/architecture"

---

### `check-architecture-drift`

> Compare the written design with the running environment and report every difference as a ticket candidate with a proposed architecture-gate color.

The architecture gate sees changes that come through pull requests; this skill finds what never did — a change made by hand in an environment, a configuration that grew outside the repo, a route opened and never drawn. It compares the tables in `c4/2-containers.md` and `c4/4-deployment.md` with the repo's IaC and redacted runtime exports, both directions: what runs but is not drawn, and what is drawn but does not run. Every difference becomes one finding with evidence and a proposed gate color — running undrawn is at least orange, a route newly reachable from outside is red — and a "drawn but not found" with possibly incomplete facts is reported with that caveat instead of a guess. It fixes nothing on the spot and edits neither the design nor the environment: a person decides which side changes. Meant for the sprint review and the moment before go live.

**Trigger phrases:** "check for architecture drift", "does the design still match what runs", "compare the environment with the diagrams", "drift check before go live"

---

### `init-architecture`

> Set up a new project repo from Dawn's Assured Delivery solution-architecture template: copy, fill placeholders by dictation, wire the agent rules.

Copies the template (`AGENTS.md`, `CONTRIBUTING.md`, CODEOWNERS, PR template, `docs/architecture/`, `docs/use-cases/`) into the repo and fills every placeholder from a one-round interview with the architect. Unanswered placeholders stay visibly open and go into `open-questions.md` with an owner; no principle, diagram element or ADR content is invented. Branch protection is reported as a manual step for an admin. Stops when `docs/architecture/` already exists. The template comes from the assured-delivery checkout the user points at, never from memory.

**Trigger phrases:** "set up docs/architecture for a new project", "copy the architecture template into this repo", "initialize the architecture docs", "scaffold the design folder"

---

### `wcag-audit`

> WCAG 2.1 Level AA (default, 50 criteria) and WCAG 2.2 Level AA (55 criteria) static source-code web accessibility audit with complete criterion accounting and evidence-backed findings.

Reviews web application source against every WCAG 2.1 A/AA (default) or WCAG 2.2 A/AA success criterion, distinguishes definite failures from rendering-dependent manual review, and writes a compliance-style report without claiming certified conformance.

A deterministic scanner (`scripts/scan.py`) inventories the source and emits candidate leads. Two evaluator subagents on distinct models (exactly two calls) decide verdicts, and the coordinator arbitrates disagreements. `scripts/report.py` merges the outputs, enforces the verdict gates (rendering-dependent criteria can only be NEEDS_REVIEW or N/A), verifies citations, and renders and checks the report. Pass `--standard 2.2` to audit against WCAG 2.2 instead of the default 2.1. Python 3.8+ is required. Run the self-tests with `python3 -m unittest discover -s plugins/aimate/skills/wcag-audit/tests`.

**Trigger phrases:** "web accessibility audit", "accessibility audit", "a11y audit", "WCAG audit", "WCAG check", "web accessibility compliance review"

---

### `review-pr`

> Review a GitLab Merge Request or GitHub Pull Request and provide findings, and post structured review comments with issue explanation plus code fixes.

Checks requested behavior, correctness, security, and concrete maintenance costs through `code-review`, then presents the findings before taking a provider-specific action. Posting comments, approving, and requesting changes require a completed review and an explicit directive; an unfinished review is not treated as clean.

When the PR/MR implements a ticket, the review also checks the code against its requirements. It does not use confidential issues, and on a repository that is not private it uses only issues from that repository or a public one, so a review comment cannot expose a private ticket.

**Trigger phrases:** "review this MR", "review this merge request", "review the gitlab MR"

---

### `resolve-pr-feedback`

> Resolve review feedback on a GitLab Merge Request or GitHub Pull Request — validate each comment, fix what holds up, push, and close the threads.

The other half of the review loop. It reads every unresolved thread, verifies each one against the real code before changing anything, and gives every comment a verdict: accept, accept with a different fix, already addressed, reject, out of scope, or needs clarification. Work happens in an isolated git worktree, runs through the project's own build, lint, and test commands, and is self-reviewed with `code-review` before anything is pushed. Replies explain what happened per thread; only threads that were actually addressed get resolved.

An incomplete self-review blocks the push even when its finding totals are zero. Large reviews must finish cross-chunk integration before the push gate is evaluated.

Rejecting feedback is a first-class outcome — with evidence, not opinion. It never force-pushes, never rewrites branch history, and never approves its own work.

Like `write-commit-message`, it runs autonomously: it decides, acts, and reports every judgment call with its one-line undo, rather than pausing for approval. It stops for three things only — no authenticated route, a missing dependency, or a request that asked for a plan first.

**Trigger phrases:** "resolve the PR feedback", "address the review comments", "fix the MR comments", "apply the review feedback"

---

### `review-and-resolve-pr`

> Run both halves of the review loop over one PR/MR in a single autonomous pass — review it, post every finding as an inline comment, then fix, push, and reply per thread.

Composes `review-pr` and `resolve-pr-feedback` and owns only the seam between them. Invoking it supplies the directive `review-pr` normally stops to ask for, so the review runs through to posting instead of ending the turn. Every finding is published at every severity before any fix is pushed, so the PR/MR record reads in the order it happened.

For a chunked review, publication waits until the shared core has checked cross-file concerns and reconciled duplicate findings. The invocation supplies size confirmation, not permission to skip a chunk or its integration.

The resolution half then validates each of those comments against the repository rather than trusting the review that wrote it. `reject`, `already-addressed`, and `needs-clarification` stay live outcomes on the run's own findings, and the report ends with a review-quality section listing every finding the run posted and then rejected — the one place the review gets marked against the code instead of against itself.

Scope stays on the threads this run created; threads a human opened are listed as untouched. It approves nothing, requests changes on nothing, and never re-reviews the pushed result — one pass, then it reports. Use `review-pr` alone when a human should see the findings before they are posted.

**Trigger phrases:** "review and fix this PR", "review this MR and resolve the feedback", "close the review loop on this PR"

---

### `fix-ci`

> Get a red GitHub PR or GitLab MR to green with small fixes that never change what the code does, and bring it up to date with its target branch.

Takes a PR/MR number or URL. After bringing the branch up to date (below), it waits for CI. When CI is red it reads the failing logs and fixes what is housekeeping: formatting and lint autofixes, type updates, calls to a renamed or deprecated API. It never changes logic, test expectations, lint or type strictness, or the CI setup, and it never silences a checker. It never changes a dependency version, with one exception: when a bump (usually Dependabot's) landed only partly and the pins of one package disagree, it moves the remaining pins to the version the PR/MR itself chose, regenerates the lockfile, and lists every moved pin in its final report. Patch and minor moves are fine; a major move only when the PR/MR itself crossed that major. A failure that only a behavior change could fix is not touched; it is reported, because the CI may have found a real defect.

Every round's changes go through `review-local` before they are committed, then are pushed to the PR/MR branch, and CI is watched again. It keeps going until the PR/MR is green. A round makes progress when a failure it targeted is gone and nothing fixed earlier came back. After two rounds in a row with no progress it stops instead of trying a third time, and reports what is still failing and why. A failure that looks like infrastructure (a lost runner, a timeout) is rerun once, not "fixed".

Every run starts by bringing the branch up to date with its target, before CI is looked at. It merges the target in (never a rebase, so no force-push) and resolves a conflict only when nothing has to be chosen: both sides added different things, a formatting difference, a lockfile regenerated from the merged manifest. If one side's change would have to be dropped or reinterpreted, it aborts the whole merge, pushes nothing, and lists the conflicting files. An unresolvable conflict ends the run, because CI on a conflicting branch cannot be trusted. Resolutions are reviewed with `review-local` against each side of the merge before they are pushed. A branch that is already current is left alone, and the update runs again if the target moves and CI cannot start.

Work happens in a throwaway worktree. Waiting is done by a bundled script (`scripts/wait-for-ci.sh`, needs `jq` and `gh` or `glab`) that blocks with a deadline and prints one verdict for both providers. It never force-pushes, merges the PR/MR itself, approves, or touches review threads. For a fork head it runs no local build or test and lets CI verify.

**Trigger phrases:** "fix the CI on this PR", "the pipeline is red on MR 42", "make the checks pass", "keep this PR green", "update this PR from main", "resolve the merge conflicts on this MR"

---

### `review-local`

> Review local code before committing for a user-defined scope such as files, folders, uncommitted changes, staged changes, commits, patches, or snippets.

Uses `code-review` for reusable analysis and returns structured findings without posting remote comments or changing the working tree. Unreviewed parts of the agreed scope are reported as unfinished work, not a clean review.

**Trigger phrases:** "review my local changes", "review this folder before commit", "review staged changes"

---

### `code-review`

> Shared, evidence-based review of intended behavior, correctness, security, and maintainability, with actionable feedback for a human or agent.

Provides the shared analysis workflow, input/output interfaces, severity classification, and feedback format used by `review-pr`, `review-local`, and the pre-push self-review in `resolve-pr-feedback`.

Every finding must identify evidence, a consequence, and the smallest safe direction. SOLID, DRY, KISS, and YAGNI help find concrete costs rather than impose textbook designs. Reviews require self-explanatory code, flag comments that repeat what the code says or excuse hard-to-read logic, preserve non-obvious *why* context, tooling directives, and required contract documentation, and check existing tests before requesting coverage. A justified departure from a local convention is not automatically a defect.

Large reviews carry contract facts and unresolved concerns between chunks, then finish with an integration step that checks cross-file seams, merges findings with the same cause, and recomputes totals. The existing 1,500-line chunking and 5,000-line size-confirmation thresholds are unchanged; necessary input clarifications are still allowed.

Machine callers receive the complete structured result for both `calling-skill` and `inline-comments`. When the review cannot start without more input, the result carries a `clarification_question` for the caller to put to the user. `summary.review_complete` is false for preflight, per-chunk results, and incomplete coverage; it becomes true only after the agreed scope and any required integration are finished. Custom callers must use the [shared chunked review protocol](skills/code-review/SKILL.md#chunked-review-protocol) rather than concatenate chunk reports, and must not pass a gate or publish a completed review from an incomplete result. The [core skill](skills/code-review/SKILL.md#output-interface) defines the contract.

The [15 fixed review scenarios](skills/code-review/evals/scenarios.json) cover useful findings, redundant comments, unsupported recommendations, uncapped maintainability findings, visible security uncertainty, cross-chunk contracts, failed or incomplete coverage, and output consistency. Use them to compare skill revisions as described in the [eval guide](skills/code-review/evals/README.md), not as an extra step in ordinary code reviews.

---

### `fetch-ticket`

> Reusable ticket reader for Jira work items, GitHub Issues, and GitLab Issues.

Parses the identifier, resolves the project's saved route, and returns one provider-neutral ticket with the description and every comment verbatim, plus the route it used and whether the ticket belongs to the current checkout. It is read-only and built to run as a lightweight subagent, so raw tracker output stays out of the calling skill's context. Used by `prepare-ticket`, `implement-ticket`, `ship-ticket`, and `review-pr`; its [`references/provider-operations.md`](skills/fetch-ticket/references/provider-operations.md) is the one place identifier rules, routes, and field mappings are maintained.

---

### `test-pr-guide`

> Produce a step-by-step manual testing guide for a branch or PR.

Analyzes the diff, identifies what changed, and writes a guide a real person can follow to verify the feature or fix works — including setup requirements, test scenarios, and expected outcomes. Supports GitLab MR URLs and local branches.

**Trigger phrases:** "how do I test this PR", "create a test plan", "write a QA checklist", "how do I test this MR"

---

### `test-pr-e2e`

> Test a PR or MR like a human QA engineer using Playwright MCP or playwright-cli.

Analyzes the diff to generate a browser test scenario list (Phase 1), then executes each scenario live in a Playwright-controlled browser with inline step logging, automatic screenshot capture on failure, and a structured inline report. Supports GitHub and GitLab PR/MR URLs and local branches, as well as multi-service features spanning several PRs across different repos (e.g. a microservice architecture where a frontend PR and one or more backend-service PRs must run together) — with a pre-flight reachability check for each service before browser execution starts. Runs against whatever is already running at the `entry_url` you give it — it never checks out a branch or creates a worktree, so the app under test must already be running the PR's code.

Requires either Microsoft's official [`@playwright/mcp`](https://github.com/microsoft/playwright-mcp) server (`browser_*` tools) or `playwright-cli` (`npm install -g @playwright/cli@0.1.22`, the version pinned in [`mcp-catalog.md`](skills/configure-mcp/references/mcp-catalog.md)). With `playwright-cli` a scenario can also be recorded as a video or a trace, kept for failures. When both are installed the backend follows the project's `aimate:tool-routing` block like the other skills: the request, then the **Live browser automation** row's preferred route and fallback, then the default, the MCP. Name `playwright-cli` in your request (e.g. "QA this PR with playwright-cli") for a single run, or run `configure-mcp`, select **Playwright** and choose **Prefer CLI** to save it in `AGENTS.md`. The block is read from the checkout the skill runs in, never from the PR under test. The skill installs neither backend and asks its questions interactively, so in a pipeline preinstall one backend and supply the answers up front; with neither present it stops at the start and says what to install.

**Trigger phrases:** "test this PR with Playwright", "browser-test this MR", "QA this PR", "QA this PR automatically", "run Playwright on this branch", "run browser tests on this PR", "test this feature across these PRs/services"

---

### `write-commit-message`

> Write a high-quality git commit message following the seven rules of great commit messages, and commit it.

Reads the staged diff, picks up a Jira key from the branch name, and writes a message with an imperative subject and a body that explains the observable problem and the approach taken. It triggers on its own whenever a commit is being authored, including mid-task when an agent is about to run `git commit`, so you rarely have to ask for it by name.

The skill is autonomous end to end — it drafts, commits, and reports the SHA and message afterwards. It never pauses for approval or asks what to stage; correct anything you dislike with `git commit --amend`.

The format rules live in one shared file, [`references/commit-message-rules.md`](skills/write-commit-message/references/commit-message-rules.md) — maintain them there and every path picks them up. This skill reads it, the repo-root [`commit-message.instructions.md`](../../commit-message.instructions.md) that serves VS Code's Generate Commit Message button forwards to it, and every other skill that commits delegates to this skill.

**Trigger phrases:** "commit this", "git commit", "write a commit message"

---

### `prepare-ticket`

> Turn a ticket into a short specification people can approve, and decide whether it is ready for development.

Works on Jira work items, GitHub Issues, GitLab Issues, and pasted tickets. The specification is written in one of four templates: feature, bug, change, or question. The top part is for a product owner: what this is about, what to decide, what is left out, and what changes, with at most 250 words before the requirements. Below the line, the builder gets a suggested direction and the rules to keep. A question is answered instead of built.

Reads the description and every comment through `fetch-ticket`, checks material claims against evidence, and follows questions until outcome decisions are settled or blocked. A final handoff challenge checks whether two developers could satisfy the wording but deliver materially different results. Small choices are left to the developer and are never put up for approval.

The report shows the full proposed description, says whether the original ticket was ready, and ends with one call: **Ready to build**, **Blocked on** a named gap and its owner, **Already done**, or **Answered**. A ticket that is already clear is not rewritten. A blocked ticket has a section "Still open, do not build yet", in its description or in a comment, that makes `implement-ticket` stop. The rules both skills share are in [`references/handoff.md`](skills/prepare-ticket/references/handoff.md). A ticket that comes back from `implement-ticket` is picked up from its open decisions; what was settled stays settled. The ticket holds the specification by default; an explicit project convention may instead make a pinned, accessible repository spec authoritative.

Every tracker write needs approval naming it. Description-only approval changes no title and posts no comments; overwriting also requires verified edit history or an approved preservation comment. The ticket is re-read just before saving, so an edit made in the meantime is not lost. The skill creates no repository files and never transitions, assigns, closes, or re-labels the ticket.

The [21 offline scenarios and comparison procedure](skills/prepare-ticket/evals/README.md) support manual or agent-driven evaluation of skill changes, not ordinary ticket preparation. They have no executable runner. The templates do: free tests in CI, and a live run on tickets with misleading titles, in `evals/prepare-ticket-templates/` in the repository.

**Trigger phrases:** "is this ticket ready for development", "prepare JIRA-123", "validate JIRA-123", "check this issue before I build it", "refine this ticket"

---

### `validate-ticket` (deprecated)

> [DEPRECATED] Renamed to `prepare-ticket`.

Kept so existing references keep working. It tells the user about the new name and then runs `prepare-ticket`. It will be removed in a future major release.

---

### `implement-ticket`

> Build a settled ticket end to end — check it against today's code, build it in a throwaway worktree, verify it, open a PR/MR, get its CI to pass, and report every deviation.

Works on Jira work items, GitHub Issues, and GitLab Issues through the saved provider route, and on a ticket pasted as plain text. The PR/MR goes to whichever code host `origin` points at, so a Jira ticket delivered as a GitHub PR or a GitLab MR works the same way. The ticket is read through `fetch-ticket`; the code-host steps live in [`references/provider-operations.md`](skills/implement-ticket/references/provider-operations.md).

Follows `prepare-ticket`: that skill settles what is wanted, this one decides how to build it. Before any code it checks four things against the branch it will build on: is the ticket settled, still true, still needed, and does it hold up against what the code shows. If only the facts are out of date, such as a moved file, it builds the agreed result on today's code and reports the correction. If a decision, fact, or prerequisite that matters is missing, it builds nothing, lists what is open and who can settle it, and points to `prepare-ticket`. A small, clear ticket needs no preparation.

The build happens in its own git worktree under `.worktrees/`, never in your checkout, and runs the repository's real test and lint commands rather than an invented subset. The finished diff is then reviewed with `review-local`, and every finding is fixed or rejected with evidence before the PR/MR opens. Agents the repository defines itself (`.claude/agents/`, `.github/agents/`) take precedence over generic ones. Every commit message comes from `write-commit-message`, scoped to the worktree. It pushes, opens the PR/MR with the right link to the ticket — `Closes #N` for GitHub and GitLab issues, `Ref: #N` when a manual step follows the merge, the key for Jira — and always removes the worktree, on success, on abandonment, and on failure. It never edits or transitions the ticket, and comments on it only when you ask.

The PR/MR opens as a draft. `fix-ci` then watches CI and makes the small fixes that do not change behaviour. When CI skips drafts and nothing else failed, it marks the PR/MR ready first so that the checks really run. For any other failure this change causes, `implement-ticket` goes back to building, verifies again, and pushes. When CI passes, or the repository has none, it marks the PR/MR ready for review. After two tries in a row without progress, or five in all, it stops. It also stops when the failure is not caused by this change, or when a review finding is still open. The PR/MR then stays a draft whose text says what fails and what was tried. It never loosens a test or a check to get CI to pass.

It runs without asking questions. It stops early only when no route works, the identifier is a PR/MR, the ticket belongs to another repository, there is nothing to build, or something that matters is open. Tell it to build anyway and it puts its choice for each open decision at the top of the report and the PR/MR. Review-only requests go to `prepare-ticket`. The report leads with those assumptions, then the corrections, the choices worth knowing, what was left out, what was verified, and how the review findings were resolved.

**Trigger phrases:** "implement ABC-123", "implement gh issue #137", "work on issue 137", "pick up this ticket"

---

### `ship-ticket`

> Take one prepared ticket all the way to a merged PR/MR and a working deploy, without a question on the way.

Works on Jira work items, GitHub Issues, and GitLab Issues, and needs a logged-in `gh` or `glab` that may merge. It runs `implement-ticket`, `review-and-resolve-pr`, and `fix-ci` one after the other, each in its own subagent. Then a fresh agent that took no part in the work checks the result against the ticket, line by line. When something is not met, the work goes back to `implement-ticket`. It stops after two repairs in a row without progress, or five in all, and when a repair is needed on a branch with somebody else's commits.

Merging can deploy, so it starts strict. It refuses a ticket that `prepare-ticket` has not made ready, that has an open point, or that people outside the project wrote or commented on. Just before the merge it reads the ticket and the PR/MR again, and stops when somebody objects or asks to wait. It merges only the commit that was checked, with the merge method the repository uses, and through its merge queue or merge train when it has one.

The rules of the repository win. When a person has to approve, the run ends with a PR/MR that is ready and says who has to act. It also stops for a change to the CI configuration you did not approve in the same session, for a manual step before the merge, and when the default branch itself is broken. Ask it to ship the ticket again and it continues where it stopped.

After the merge it watches what the merge started. It never confirms a deploy that waits for a person. When a deploy fails, it opens a PR/MR with a fix or a revert and leaves merging that to you.

**Trigger phrases:** "ship ABC-123", "ship issue 123", "implement, review and merge #123"

---

### `write-plan`

> Turn a prepared ticket into small, sized tasks to discuss or estimate from.

Lists the tasks in dependency order, each with a size (`S`, `M`, or `L`) and a check for when it is done. The plan is a reference: `implement-ticket` works from the ticket.

**Trigger phrases:** "create an implementation plan", "break down a ticket", "plan this task"

---

### `estimate-time`

> Add a time estimate in hours to an existing implementation plan.

Reads a saved `write-plan` plan and writes an hour estimate back into it: a per-task risk multiplier from the Design Tree, `XS`/`S`/`M`/`L` mapped to hours, and the estimation table. For story-point sizing, use `estimate-size` instead.

**Trigger phrases:** "estimate this plan", "how long will this take", "add a time estimate"

---

### `estimate-size`

> Estimate software tickets with a complete, configurable relative-sizing workflow.

Provides a complete built-in approach for projects without local estimation rules, while also supporting project-defined scales and exceptions or a one-off custom scale. It uses repository and historical context to calibrate estimates, explains the size drivers, and recommends splitting oversized work. It does not convert points to hours.

**Trigger phrases:** "size this story", "assign story points", "check this estimate", "estimate work item"

When a dedicated project-specific estimation skill applies, that skill takes precedence and this skill should not interfere. When a project has only local rules, this skill applies those rules over its built-in defaults.

**Using your own estimation rules.** Local rules are picked up from project context (contribution guides, team handbooks, estimation docs) or supplied directly in the prompt. Examples:

- Local policy from the repo: `Size NIO-123 using our estimation guidelines in docs/estimation.md`
- Partial override (your scale, built-in workflow): `Assign story points to this ticket — we only use 1, 2, 3, 5 and 8`
- Non-numeric team scale: `Size this story on our T-shirt scale (S/M/L/XL)`
- One-off custom scale, without making it project policy: `Just for this one: rate this ticket 1-10 on implementation risk`

---

### `write-prd`

> Create a PRD and user stories through user interview, codebase exploration, and component design.

Guides you through building a complete Product Requirements Document by interviewing you about the problem, exploring the codebase, sketching major components, and writing the final PRD as a Markdown file.

**Trigger phrases:** "write a PRD", "create a product requirements document", "write user stories", "plan a new feature"

---

### `write-readme`

> Generate a consistent, high-level README for any codebase or repository.

Explores the repository structure and produces a README following a
fixed section order — title, dev setup, overview, project structure,
database, configuration, testing, and CI/CD. Skips sections that don't
apply. One predictable layout across all company projects.

**Trigger phrases:** "write a readme", "generate readme", "create readme",
"project is missing documentation"

---

## MCP Servers

`aimate` is skills-first and does not bundle MCP servers. Configure only the integrations a project or client needs in that checkout's `.mcp.json` or equivalent host project configuration.

Run the `configure-mcp` skill to inspect existing project configuration, validate installed official CLIs and MCP connections, and configure GitLab or GitHub plus optional Atlassian, Figma, and Sentry integrations. It saves preferred and fallback routes in `AGENTS.md`, safely merges configuration, and uses client-specific MCP names such as `atlassian-acme`.

This avoids prompting every user to connect accounts they do not have and allows different client checkouts to use different GitLab instances or Atlassian sites.

### Per-client pattern

Keep the MCP configuration with the client checkout:

```text
clients/
├── acme/.mcp.json
└── contoso/.mcp.json
```

If two clients share one workspace, give each server a distinct name:

```json
{
  "mcpServers": {
    "atlassian-acme": {
      "type": "http",
      "url": "https://mcp.atlassian.com/v1/mcp/authv2"
    },
    "atlassian-contoso": {
      "type": "http",
      "url": "https://mcp.atlassian.com/v1/mcp/authv2"
    }
  }
}
```

Authenticate each named connection with the matching client site. Never commit real tokens or passwords.

### Manual templates

Copy-paste templates are available in [`skills/configure-mcp/assets/templates`](skills/configure-mcp/assets/templates):

- GitHub Cloud
- Atlassian Cloud
- Figma
- Sentry Cloud and self-hosted Sentry
- combined example project configuration
- `AGENTS.md` tool-routing block
- optional Jira guidance for `AGENTS.md`
- the secrets rule for `AGENTS.md`
- a minimal Claude Code import for `CLAUDE.md`

The capability routing, selected implementations, validation commands, wizard questions, and version policy are documented in [`mcp-catalog.md`](skills/configure-mcp/references/mcp-catalog.md).

### Keep credentials out of agent output

Everything a command prints enters the conversation and the saved transcripts. A credential can get there without anyone asking for it: a URL with a login in it, a trace that records request headers, a script that prints an Authorization header. A skill only protects you when it is loaded, so the safest place for the rule is your own agent instructions.

Run `configure-mcp` and accept the secrets offer to add this block to the project's `AGENTS.md`. It shows the text first and asks before writing. Rerunning it updates the block in place.

```markdown
<!-- aimate:secrets:start -->
## Secrets

Never print a credential, an Authorization header or a URL that contains credentials, whether in a command, script, log, trace, report or subagent brief. Print only length or presence, refer to a secret by name (for example `env:NAME`), and if one appears in output, say so at once so it can be replaced.

Do not run `gh auth token`, `env` or `printenv`, and do not print the `gh` or `glab` configuration files, because they hold tokens. Pass this rule on in every subagent brief.
<!-- aimate:secrets:end -->
```

To cover every project, paste the same text, without the marker lines, into your user-level instructions, such as `~/.claude/CLAUDE.md`. `configure-mcp` never writes to that file.

This is plain instruction text, so it works on every host and needs no hook. It reduces the risk and does not guarantee it: if a credential does appear in output, replace it.

### CLI and MCP routing

- Local Git operations always use `git`.
- GitLab repository operations always use the official `glab` CLI.
- GitHub repository operations use the saved `gh` or GitHub MCP route.
- Jira uses the saved `acli` or Atlassian MCP route; Confluence requires Atlassian MCP.
- Figma design context requires Figma MCP.
- Sentry investigations use Sentry MCP; releases, source maps, and debug symbols use `sentry-cli`.

An explicit instruction in the current request overrides the project routing. Skills automatically try its configured fallback and do not ask again while either route works. Claude Code projects can import the same policy from `CLAUDE.md` with `@AGENTS.md`.

### GitLab CLI prerequisite

Install and authenticate the official GitLab CLI before using GitLab skills:

```bash
brew install glab
glab auth login
glab repo list --member
```

For non-Homebrew platforms, use the official [`glab` installation options](https://gitlab.com/gitlab-org/cli/-/blob/HEAD/docs/installation_options.md). The final command is a read-only check that confirms the authenticated account can list its member projects.

## Upgrading to 2.0.0

Version 2.0.0 removes the globally bundled Figma, GitLab, and Atlassian MCP servers. Existing authenticated host connections are not copied automatically.

After upgrading:

1. Remove or disconnect any old plugin-owned Aimate MCP entries if your host retains them.
2. Open each client project and run `configure-mcp`.
3. Select only the integrations that project needs.
4. Reload the MCP host and complete authentication for the new client-specific server names.

See [`RELEASE_NOTES.md`](RELEASE_NOTES.md) for the full migration notes. This change supersedes and closes [#16](https://github.com/Dawn-Technology/aicelerate/issues/16).

## Spec-Driven Development Workflow

The main workflow is **`write-prd` → `prepare-ticket` → `implement-ticket` → `review-pr`**. When nobody needs to look before the merge, `ship-ticket` runs everything after `prepare-ticket` in one go. Use `write-prd` to kickstart larger features or applications in greenfield projects with epics and user stories. If you already have a ticket or user story, start directly with `prepare-ticket`.

Planning and estimation are optional between preparation and implementation: use **`write-plan` → `estimate-time`** for an hour estimate, or **`write-plan` → `estimate-size`** to size the ticket in points using the plan.

The plugin intentionally does **not** include a pre-configured coding agent. Projects vary significantly in language, tooling, and conventions. It is expected that each team brings their own coding agent and project-specific skills on top of this shared foundation.

The sections below describe the main workflow and optional supporting steps. Where specs live and what happens to them after a change ships is covered in [Where specs live](#where-specs-live) at the end of this section. In short: the spec is a file in the repo and the tracker links to it, never the other way round.

`aimate` does not bundle MCP connections. Run `configure-mcp` per client checkout to validate existing `gh`, `glab`, or `acli` authentication, add only the MCP connections the project needs, and save preferred and fallback routes. Skills reuse that routing policy without asking every time. See [MCP servers](#mcp-servers) for routing, the per-client pattern, and migration guidance. `gh`, `glab`, and `acli` are not installed automatically; see the CLI catalog's [Install](skills/configure-mcp/references/mcp-catalog.md#github-cli) entries for each tool's official installation options.

> [!NOTE]
> [Spec-Driven Development](https://specdriven.ai/) is a methodology not yet solidified. See [Understanding Spec-Driven Development](https://martinfowler.com/articles/exploring-gen-ai/sdd-3-tools.html)
> We are learning and experiecing pratical implementation. For now aimate and following documenation assumes at least the first maturity level which is a spec-first development flow.

---

### Stage 1 — Kickstart with a PRD (larger greenfield work)

Use `write-prd` to turn a larger feature or application idea into a Product Requirements Document with epics and user stories. Commit the PRD to the repo under `docs/specs/` and link the Jira ticket to that file — do not paste the PRD into the ticket. Reference designs from Figma and link back to the originating Jira issues. Take each resulting ticket or user story through `prepare-ticket`.

| Tool | Source | Purpose |
| --- | --- | --- |
| `write-prd` | aimate | Interview-driven PRD creation with codebase exploration and component sketching |
| Figma MCP | Project-configured via `configure-mcp` | Inspect designs, read component specs, and pull design context directly into the PRD |
| Jira via `acli` or Atlassian MCP | Project-configured via `configure-mcp` | Read linked Jira issues for acceptance criteria, and link the ticket to the committed PRD file |

---

### Stage 2 — Prepare the Ticket

Start here when you already have a ticket or user story. `prepare-ticket` checks the claims against the repository, resolves material outcome decisions, and rewrites the description as an **intent-driven specification**. It states why the change matters, the intended outcome, acceptance criteria, and boundaries, while leaving implementation choices to the developer. It assesses readiness and saves only approved changes; the ready specification feeds optional planning or goes directly to `implement-ticket`.

| Tool | Source | Purpose |
| --- | --- | --- |
| `prepare-ticket` | aimate | Turn a Jira, GitHub, or GitLab ticket into an intent-driven specification and assess its readiness |
| `grilling` | External | Relentlessly interview yourself on the problem, constraints, and assumptions until shared understanding is reached |
| Jira via `acli` or Atlassian MCP | Project-configured via `configure-mcp` | Read existing Jira tickets for background context before defining scope |

---

### Optional — Decide Architecture

Document key architectural decisions as ADRs — structured enough for a coding agent to implement without follow-up questions. Store ADRs in the repo alongside the spec; unlike PRDs and plans, ADRs are durable architectural records and are not retired.

| Tool | Source | Purpose |
| --- | --- | --- |
| `review-architecture` | aimate | Find where the current design hurts most, from git churn, import checks and design rules, and whether the runtime and frameworks are still supported, before deciding what to change |
| `init-architecture` | aimate | On a new project, copy the solution-architecture template into the repo and fill it by dictation |
| `draft-architecture` | aimate | On an existing system, draft `docs/architecture/` from the IaC and redacted runtime exports, every element with a source, for an architect to curate |
| `check-architecture-drift` | aimate | Compare the design with the environment and turn every difference into a ticket candidate with a proposed gate color |
| `grilling` | External | Stress-test architectural options before committing |
| `adr-writing` | External | Write Architectural Decision Records in MADR format |

---

### Optional — Plan & Estimate

Optionally turn the prepared ticket into sized tasks: something to discuss the approach with, take into refinement, or estimate from. The plan is a reference; `implement-ticket` works from the prepared ticket, not from the plan. Use `estimate-time` for an hour estimate, or `estimate-size` for the whole ticket's relative size in points using the plan as context. Sync the estimate and status back to the tracker when planning or sales needs it.

| Tool | Source | Purpose |
| --- | --- | --- |
| `write-plan` | aimate | Turn the prepared ticket into sized tasks to discuss or estimate from |
| `estimate-time` | aimate | Add an hour estimate to the plan when a time forecast is needed |
| `estimate-size` | aimate | Size the whole ticket in points using the plan as context |
| Jira via `acli` or Atlassian MCP | Project-configured via `configure-mcp` | Update Jira tickets with estimates and move issues into the sprint |

---

### Stage 3 — Implement

Hand the prepared ticket, plus any optional plan and estimate, to `implement-ticket` or your team's coding agent. Choose the coding agent, model, and project-specific skills that fit your stack.

For work tracked as a ticket — Jira, GitHub, or GitLab — `implement-ticket` covers this stage end to end: it checks that the ticket is settled and fits today's code, sends it back to `prepare-ticket` when a decision is open, builds it in an isolated worktree, runs the project's own checks, opens a draft PR/MR, and marks it ready for review once CI passes.

| Tool | Source | Purpose |
| --- | --- | --- |
| `implement-ticket` | aimate | Check a prepared Jira, GitHub, or GitLab ticket against today's code, build it in an isolated worktree, verify it, open the PR/MR, get its CI to pass, and report deviations from the ticket |
| `ship-ticket` | aimate | Run this stage and the next in one go for a prepared ticket: build, review, check against the ticket, merge within the repository's rules, and watch the deploy |
| Context7 MCP | Recommended MCP | Pull in up-to-date, version-specific library docs to prevent hallucinated APIs |
| Figma MCP | Project-configured via `configure-mcp` | Reference component specs and design tokens when generating UI code |
| `glab`, `gh`, or GitHub MCP | Project-configured via `configure-mcp` | Create pull requests for changed code; GitLab always uses `glab` |

---

### Stage 4 — Review

Review the resulting code changes for correctness, quality, and security, then work the feedback back into the branch. `review-pr` and `resolve-pr-feedback` are the two halves of the same loop, and both use `glab` for GitLab and the saved `gh` or GitHub MCP route for GitHub. Run them separately when a human should read the findings before they are posted, or `review-and-resolve-pr` to close the whole loop in one autonomous pass.

| Tool | Source | Purpose |
| --- | --- | --- |
| `review-pr` | aimate | Comprehensive MR/PR review with inline comments and code fix suggestions through the saved provider route |
| `resolve-pr-feedback` | aimate | Validate the review threads, fix what holds up in an isolated worktree, run the project's quality gates, self-review, push, and reply per thread |
| `review-and-resolve-pr` | aimate | Both halves in one pass — review, publish every finding as an inline comment, then fix, push, reply per thread, and report the addressed findings |
| `fix-ci` | aimate | Bring the PR/MR up to date with its target, then watch CI and push behavior-neutral fixes until it is green |
| `asvs-audit` | aimate | OWASP ASVS 5.0 Level 1 security audit with evidence-backed findings; also the place to check known vulnerabilities that `review-architecture` leaves out |
| `glab`, `gh`, or GitHub MCP | Project-configured via `configure-mcp` | Fetch the diff, read existing comments, and post structured review comments |

---

### Supporting Tools — Test & Ship

Produce a manual test guide and open the merge request. Local Git handles branch creation and push; the official `glab` CLI opens the MR.

| Tool | Source | Purpose |
| --- | --- | --- |
| `test-pr-guide` | aimate | Step-by-step manual testing guide for a branch or MR |
| `write-commit-message` | aimate | Draft the commit message from the staged diff — triggers automatically on every commit |
| `glab` | Installed and authenticated locally | Open the MR with description and labels after local Git pushes the branch |

---

### Where specs live

The workflow above produces specs. This part covers where they are stored and what happens to them once a change ships. The rule that makes the whole thing work: **the spec is a file in the repo, and the tracker links to it — never the other way round.**

We work across Jira, GitLab issues, and GitHub depending on the client. The repo is the only thing every project has in common, so the repo is where the spec belongs. That keeps the rule the same everywhere and puts the spec next to the code it describes.

**In the repo:** the PRD and the plan, as markdown, under `docs/specs/<ticket-id>-<slug>.md` (or split into `.prd.md` and `.plan.md` when large). The ticket ID in the filename keeps the spec and the ticket traceable in both directions. They change in the same pull request as the code they drive, so a reviewer sees intent and implementation together.

**In the tracker:** status, assignee, sprint, estimate, and discussion, plus one link to the spec file pinned to a commit. Link rather than paste the requirements in, so nobody ends up reading a stale copy instead of the real spec.

#### A spec is not documentation, so the folder does not bloat

The common worry is that `docs/specs/` becomes a swamp of stale files. That happens when specs are treated as permanent documentation. They are not. A spec describes one change and stops being edited once that change ships. Documentation describes the system as it is now and lives forever. Keep the two apart, retire finished specs out of the active folder, and the working area stays lean.

- **One spec, one change.** A spec covers a single ticket. Once it merges you stop editing it; the next change gets its own file. Every spec has a natural end.
- **Keep the PRD small; keep the plan granular.** A PRD over roughly two pages is usually two tickets — if `write-prd` produces something sprawling, split the work rather than writing a monster. Plans are different: an atomic, dependency-mapped plan is legitimately long, so judge it by whether the tasks are small and the scope is still one ticket, not by page count. If a single spec covers so much that its plan balloons, that is a sign to split the ticket, not to trim the plan.
- **Retire when the ticket is closed.** While the ticket is open the spec stays in `docs/specs/`, because a feature is often hardened or hotfixed after merge and the spec is still the live reference then. When the ticket is closed, move the spec to `docs/specs/done/` in a small cleanup PR. The active folder stays lean and the spec is kept, not thrown away.
- **Do not curate `done/`.** It is a growing pile on purpose and nobody maintains it. It sits out of the active folder, so it does not clutter daily work, and it has a defined future use (see below).
- **ADRs are not retired.** ADRs live in the repo like specs, but they stay put when the ticket closes. An architectural decision stays true after the change ships, so it is a durable record, not a disposable spec.
- **Do not duplicate real docs.** If a fact is true beyond this one change, it belongs in a README or an architecture doc, and the spec links to it. Duplication is what "bloat" usually means.

#### Why we keep retired specs

While the change is being built, the spec is the truth about what we are building — what `write-plan` plans against and `estimate-time` estimates against, what `review-pr` checks, and what a second dev reads to understand what "done" means. That job ends when the ticket closes.

Once the code merges, the truth about what the system *does* moves to the code itself, because the code is the running, tested answer. So we take the spec out of the active folder; as a live document it would start to mislead the moment the next change touches that area. But the spec still holds one thing the code never will: the *why*, including the alternatives that were rejected. That record has value beyond the change, which is why we keep it in `done/` rather than delete it.

The real reason to preserve it is the delivery factory on our roadmap. An autonomous or semi-assisted delivery system needs intent and constraints at retrieval time, cheaply, without reconstructing them from a diff. A spec is the highest-quality "why" we ever capture about a change, written when it is true and tied to a commit, which makes the `done/` pile the natural corpus to seed the factory's memory layer later. Deleting specs today would destroy that corpus, and intent thrown away cannot be recovered. Git history technically keeps deleted files, but not as something you can point an ingestion job at; a `done/` folder is an enumerable dataset sitting ready.

Nothing here asks you to do factory work today. Keep writing and retiring specs as described. Once a repo is onboarded into the factory, retiring will mean ingest into the memory layer and then remove from `done/`, and this section will be updated to say so.

#### Quick checks before you merge

- Is there a spec file for this work in `docs/specs/`?
- Does the ticket link to it, rather than repeat it?
- Does the spec describe what the diff actually does?
- Is the PRD focused on this one change, not a permanent doc in disguise, and is the scope still a single ticket?

---
