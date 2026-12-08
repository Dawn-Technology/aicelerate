# Decision-Layer Review: Research Foundation and Design Reference

AI coding tools have shifted where risk concentrates during code review. Automated review catches syntax errors, common bugs, and security issues reliably, while increasing the speed and volume of pull requests beyond what a human can absorb line by line. What gets lost is shared understanding: what was actually built as a coherent whole, why responsibilities landed in one module or repository rather than another, and how to defend those trade-offs to a client or on-call engineer.

This document records the research, empirical evidence, four-stage framework, live test-drive lessons, and v1 scoping decisions behind `understand-pr` (currently WIP in `plugins/aimate/skills/understand-pr/`). It serves as the maintainer reference for evolving the skill and any future sibling skills in `aimate`.

## 1. Problem Statement and Motivating Cases

Before AI-assisted development, a reviewer who lost the big picture could ask the author why a component was placed in a specific layer. That fallback is weakening. When developers delegate substantial implementation and design work to coding agents, the reasoning behind structural choices often never forms in the author's mind either.

The result is a two-sided failure. Neither the author nor the reviewer holds a working mental model of the change, even when tests pass, static analysis is clean, and AI review finds no defects. Reading the diff does not fix this: past a few hundred lines, flat diffs strip away narrative order and architectural boundaries, turning review into pattern-matching for surface plausibility.

Two anonymized real-world review cases grounded this design:

| Case | Shape and volume | Core comprehension challenge |
| --- | --- | --- |
| Multi-repository library migration | ~19,200 added lines across 312 files, 92 commits, two coupled repositories, and two upstream libraries | Why security validation, key management, and session isolation were split across application, shared bundle, and upstream layers — and whether they respected the client's single-choke-point rule and isolated blue/green deploy model. |
| Single-repository integration MR | ~6,100 added lines across 81 files inside one monorepo (shared library + API), AI-generated | Whether a temporary authentication seam truly fit the real OAuth end-state, whether a new HTTP transport aligned with an existing resilience plan in `docs/`, and whether an experimental CLI command had hidden write side effects. |

## 2. Theoretical Foundations and Empirical Evidence

The gap described above is documented across classic software engineering theory and 2025–2026 empirical studies on AI-assisted development.

### Programming as Theory Building (Naur, 1985)

Peter Naur argued that a program is not its source code. It is a "theory" held in the minds of the people who built it: a structured understanding of how real-world problems map onto the implementation, why alternatives were discarded, what constraints must hold, and how the system can safely change. Source code is only a partial projection of that theory.

AI coding agents accelerate source-code production without automatically building human theory. Chat transcripts and scratch notes leave behind a trace of generation, not the verified mental model that forms when a human evaluates assumptions and trade-offs firsthand.

### The Triple Debt Model (Storey, 2026)

Margaret-Anne Storey (ACM Queue 24(2), `arXiv:2603.22106`) extends technical debt into three interacting layers of software health:

| Debt type | Where it lives | What breaks | Caught by |
| --- | --- | --- | --- |
| Technical debt | The code | Duplication, complexity, bugs, weak structure | Linters, tests, static analysis, AI code review |
| Intent debt | Missing externalized artifacts | Goals, constraints, trade-offs, and rejected alternatives are never recorded | Author decision records, explicit specs, curated rationales |
| Cognitive debt | People's minds | Team loses the shared mental model needed to explain the system or predict change impact | Human sensemaking, active interrogation, teach-back |

These three debts amplify one another. Missing intent makes it impossible for humans or agents to tell whether a quirk is deliberate or accidental, which erodes shared understanding and accelerates technical debt. AI review clears technical debt well, leaving intent debt and cognitive debt as the dominant unaddressed risks.

### Why Passive AI Summaries Fail (Anthropic, 2026; Cognitive Load Study, 2026)

A natural first instinct is to ask an AI to summarize large pull requests. Cognitive science and controlled trials show why passive summaries create an illusion of explanatory depth (feeling like you understand a mechanism because an explanation reads smoothly, until asked to defend or perturb it) without transferring a working mental model.

In Anthropic's January 2026 randomized controlled trial of 52 engineers learning an unfamiliar library, participants who used AI assistance scored 17 percentage points lower on comprehension tests than those who coded by hand (50% vs. 67%, p = 0.01), with pure AI delegation averaging below 40%. The largest drop appeared on debugging and conceptual questions. The minority of AI-assisted participants who maintained mastery (65% or higher) shared one behavior: cognitive engagement through conceptual inquiry and follow-up questioning rather than delegation.

A November 2026 study on cognitive load in AI-assisted code comprehension (`arXiv:2611.12019`) reinforced this finding. Passive AI reading support increased objective cognitive workload by 11.2% (measured via dual-task reaction time) with a 6.9% carryover penalty during subsequent testing, while producing no improvement in comprehension scores. Participants felt the task was easier while bypassing deeper analysis.

### Productive Friction and Curated Understanding (Storey, 2026)

In *Cognitive Tours: Making Understanding a Deliverable in AI-Assisted Development* (`arXiv:2611.08456`, Nov 2026), Storey proposes dividing work between humans and AI around productive friction: keeping the effort that actually builds understanding in human hands while letting AI remove the mechanical toil of discovery and drift detection.

In her Cognitive Tours prototype, AI skills inspect git history and linked artifacts to flag staleness, rank unrecorded decisions, and interview the author with targeted questions ("What was decided, in your words? What else did you consider, and why not?"). The AI supplies facts and structure, but never ghostwrites the rationale unless explicitly requested after the human tries first.

### Mental Model Comparison in Code Review (2025) and Scale Breakdown (2026)

Academic work on the Code Review Comprehension Model (`arXiv:2503.21455`, 2025) extends Letovsky's comprehension theory to pull requests: reviewers evaluate changes by building a mental model of the diff and comparing it against their mental models of the broader system, the expected solution, and an ideal solution. When diff volume exceeds working memory, that comparison collapses.

Industry data confirms the collapse in practice. Salesforce Engineering (Jan 2026) reported that as AI-driven PRs regularly crossed 20 files and 1,000 lines, review time plateaued or declined on the largest PRs — a signal of ritual approval rather than genuine engagement. Multi-repository tooling such as Qodo's cross-repo review (2026) likewise highlights that contract shifts and duplicated policy across coupled repositories stay invisible whenever PRs are reviewed one repository at a time.

## 3. Landscape of Existing Approaches (2025–2026)

Storey classifies understanding tools along four design dimensions: when the artifact is created, how much AI writes, what it records, and who consumes it.

| Category | Representative tools / patterns | Strength | Limitation |
| --- | --- | --- | --- |
| Passive generation | DeepWiki, Google Code Wiki, PR summary bots, Simon Willison's Linear Walkthroughs and Interactive Explanations | Fast orientation on what exists and how code flows. | Passive consumption creates an illusion of understanding; rarely captures rejected alternatives. |
| Trace and record capture | SpecStory, Bram, traditional ADRs, PR intent notes | Preserves raw history or formal architectural records. | Chat logs are too noisy for reviewers; manual ADRs are routinely skipped under AI speed. |
| Human-curated maps + AI auditing | Storey's Cognitive Tours, Habitat Thinking's Diagnostic Legibility (dual architectural/domain model with challenge-refine cross-checks) | Surfaces structural seams and fights staleness while preserving author sensemaking. | Primarily solves author-side intent debt; still needs a reviewer-side protocol for large PRs. |
| Active interrogation | Socratic `/grill-me`, Anthropic Conceptual Inquiry mode, Feature Comprehension Score (measuring *why* vs. *what*) | Forces active retrieval and exposes gaps in reasoning immediately. | Needs a cross-layer structural map first so questioning targets real load-bearing boundaries instead of random code. |

No single mechanism resolves both intent debt and cognitive debt. A complete long-term workflow pairs author-side decision extraction with a reviewer-side active interrogation loop anchored in a cross-layer map.

## 4. The Four-Stage Decision-Layer Review (DLR) Vision

Decision-Layer Review separates two activities that traditional pull-request review mixes together:

- Pass 1 (Code Correctness, AI-led, per repository): checks bugs, security, test coverage, and local maintainability (`review-pr` / `code-review`). Answers: "Is the code solid?"
- Pass 2 (System Fit and Theory Transfer, human-led and AI-scaffolded, per Change Set of 1–N PRs): Answers: "Do I understand what was built, does the design fit our system and client, and can we defend and maintain it?"

The full Pass 2 vision has four stages:

1. **Stage 1 — Cross-Layer Placement Map (AI extracts behind the scenes):** Inspects 1–N PRs/MRs, lockfiles/dependency pins, and existing repository plans/docs (`AGENTS.md`, `docs/`, `README.md`), mapping capabilities against architectural layers rather than listing files.
2. **Stage 2 — Author Decision Ledger (deferred future sibling skill):** Before opening a high-impact PR, an AI interviews the author (without ghostwriting) to record compact Decision Cards covering placement, rejected alternatives, blast radius, and stopgap exit triggers.
3. **Stage 3 — Reviewer Interactive Walkthrough (shipped in v1 as `understand-pr`):** Walks the reviewer through the change one area or tension at a time in plain English, elicits unwritten project/client rules, verifies claims against actual code behind the scenes, and turns real clashes into file-cited PR/MR comments.
4. **Stage 4 — Teach-Back Gate and Durable ADR (deferred future sibling skill):** Confirms the reviewer can explain the settled design without notes and graduates settled decisions into a committed ADR once review threads close.

## 5. Lessons Learned from Live Test-Drives

Two live test-drives — one on a coupled two-repository migration (~19,200 LOC, GitHub) and one on a single-repository integration MR (~6,100 LOC, GitLab) — validated Stages 1 and 3 and established six concrete rules now encoded in `understand-pr`:

1. **Separate human explanation from code evidence completely.** Naming files, classes, XML URIs, or line numbers inside the conversational explanation caused immediate cognitive overload. Explaining every area in pure plain-English concepts (zero code references) made complex architectural trade-offs click immediately; `path:line` citations belong strictly in silent verification and in posted PR/MR comments.
2. **Elicit unwritten project/client rules and the review bar up front.** The highest-leverage findings in both test-drives came only after the reviewer stated unwritten constraints (such as a client's single-choke-point library policy, an isolated load-balancer deploy model, or whether an MR's bar is production foundation versus throwaway POC). No AI reading code alone can infer those rules; the skill must ask 1–2 short framing questions before judging tensions.
3. **Pace strictly one tension or section per turn.** Dumping a full map and multiple tensions at once reproduces the exact overload the skill exists to eliminate. Present the plain-English findings clearly in text before asking how to proceed.
4. **Treat single-repo PRs as first-class, with multi-repo as an extension.** Large single-repository MRs suffer from the exact same comprehension and fit gaps (auth seams that don't match end-state architecture, clashes with existing resilience plans in `docs/`, hidden write side effects in "read-only" tooling). Supporting 1 PR by default and 1–N linked PRs when supplied keeps the skill useful every week.
5. **Check dependency pins, lockfiles, and existing repo docs in Stage 1.** Comparing lockfiles across coupled PRs surfaced cross-repo version drift in seconds; reading existing `docs/` plans on a single-repo MR surfaced an architectural clash against an agreed resilience strategy that no diff-only review would see.
6. **Treat evidence-backed author questions as a valid Stage 3 outcome.** When Stage 2 was skipped, turning thousands of lines of diff into three to five sharp, file-cited questions the reviewer genuinely understands and owns is itself a successful comprehension outcome.

### Follow-Up Test-Drive Refinements (Four Live Skill Runs)

Four subsequent runs of the shipped WIP skill — one ~600-file frontend modernization MR on GitLab and three individual commits / sub-PRs inside a private multi-issue security advisory fork on GitHub (including a side-by-side run with `review-pr` on the same 63-line commit) — validated the two-pass split and surfaced five concrete refinements now folded into `SKILL.md`:

- **Complexity, not just diff size, triggers value.** On a 63-line security commit, `review-pr` reported zero blockers and one optional test nit, while `understand-pr` uncovered upfront stage registration leaving consent protected only by accident, inconsistent session cleanup, and an unverified cross-service trust boundary. Supporting individual commits and sub-PRs makes the skill useful for slicing combined PRs and reviewing stateful security changes too.
- **Keep messages short and never repeat the Big Picture.** Reprinting the overview on top of Tension 1 after framing questions created ~3,500–4,000 character walls of text that broke comprehension; jumping straight to a concise (~150–250 word) Tension 1 and pausing cleanly after any clarifying question kept the pace working.
- **One tension = one decision.** Bundling three or four unrelated build or UX sub-issues under one numbered tension reintroduces the overload the skill is meant to remove.
- **Only ask unwritten questions.** Asking factual topology questions that can be verified from locally available sibling repos or configs creates avoidable friction; framing questions must stay focused on review bar, ownership, and release rules.
- **Separate comment prose from placement anchors and support pending reviews.** Reviewers preferred concise plain-English review comments (without inline class/method clutter) paired with an explicit `file:line` anchor outside the quote — labeled with the merge-target PR when reviewing a sub-PR or commit — plus the option to open a pending (draft) review with inline suggestions.

## 6. Scoping Decision for `aimate` (Ship v1 Standalone, Defer Stages 2 and 4)

Building all four stages up front would introduce untested ceremony. Both test-drives demonstrated that Stages 1 and 3 deliver immediate value completely standalone — even when no author decision ledger exists yet.

| Stage | Status in `aimate` | How coherence is preserved |
| --- | --- | --- |
| Stage 1 + Stage 3 (Reviewer walkthrough) | Shipped as WIP skill `understand-pr` | Sits beside `review-pr` under "On the PR". Works on 1–N PRs/MRs on GitHub or GitLab. |
| Stage 2 (Pre-PR author interview) | Deferred until real team pull | `understand-pr` checks for an existing decision/rationale section in the PR description and starts from it when present. |
| Stage 4 (Teach-back + ADR graduation) | Deferred until post-reply loop is tested | `understand-pr` closes with a short "solid vs. flagged vs. maintenance notes" summary ready to feed a future ADR skill (such as `vercel/ai — adr-skill`). |

### Boundary Against Existing `aimate` Skills

| Existing skill | Owns | Distinct from `understand-pr` because |
| --- | --- | --- |
| `review-pr` / `code-review` | Line-level correctness, bugs, security, style, inline code fixes. | `understand-pr` focuses on conceptual comprehension, boundary placement, and client/system fit without reading the diff line by line. |
| `test-pr-guide` / `test-pr-e2e` | Manual QA steps and live browser testing. | `understand-pr` tests architectural fit and human mental models, not UI/runtime QA flows. |
| `review-architecture` | Whole-codebase hotspot/churn health and refactoring roadmaps. | `understand-pr` scopes strictly to 1–N open PRs/MRs. |
| `check-architecture-drift` | Comparing `docs/architecture/` C4 tables against IaC and runtime exports. | `understand-pr` reconciles PR design choices against team/client rules and existing repo docs. |

### Open Questions Still to Validate on This WIP Branch

- Closing the loop after author replies: once an author answers the questions raised by `understand-pr`, does a short follow-up pass give the reviewer enough confidence to click Approve?
- Reviewer unfamiliarity: both test-drives involved a reviewer who knew the client context well; verify how well the framing questions work when the reviewer is newer to the project.
- Routing accuracy: confirm through real Copilot CLI / Claude Code runs that `understand-pr` fires cleanly on comprehension prompts without stealing routine `review-pr` prompts.

## 7. References

- Naur, P. (1985). *Programming as Theory Building*. Microprocessing and Microprogramming, 15(5), 253–261.
- Storey, M.-A. (2026). *From Technical Debt to Cognitive and Intent Debt: Rethinking Software Health in the Age of AI*. ACM Queue, 24(2). https://arxiv.org/abs/2603.22106
- Storey, M.-A. (2026). *Cognitive Tours: Making Understanding a Deliverable in AI-Assisted Development*. https://arxiv.org/abs/2611.08456
- Anthropic Research (Jan 2026). *How AI Assistance Impacts the Formation of Coding Skills*. https://www.anthropic.com/research/AI-assistance-coding-skills
- Cognitive Load in AI-Assisted Code Comprehension (Nov 2026). *Feeling Easier, Working Harder: Cognitive Load in AI-Assisted Code Comprehension*. https://arxiv.org/html/2611.12019v1
- Code Review Comprehension Study (2025). *Code Review Comprehension: Reviewing Strategies Seen Through Code Comprehension Theories*. https://ar5iv.labs.arxiv.org/html/2503.21455
- Salesforce Engineering (Jan 2026). *Scaling Code Reviews: Adapting to a Surge in AI-Generated Code*. https://engineering.salesforce.com/scaling-code-reviews-adapting-to-a-surge-in-ai-generated-code/
- Willison, S. (2026). *Agentic Engineering Patterns — Interactive Explanations & Linear Walkthroughs*. https://simonwillison.net/guides/agentic-engineering-patterns/interactive-explanations/
- Habitat Thinking (2026). *Diagnostic Legibility (`ai-literacy-superpowers`)*. https://habitat-thinking.github.io/ai-literacy-superpowers/plugins/diagnostic-legibility/
- Qodo Documentation (2026). *Cross-Repository Code Review*. https://docs.qodo.ai/governance/cross-repo-code-review
