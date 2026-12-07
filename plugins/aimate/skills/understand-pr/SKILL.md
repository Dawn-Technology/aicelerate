---
name: understand-pr
description: "Walk through a pull request or merge request (or a linked set of PRs/MRs across repositories) to form a clear mental model of what changed, why responsibilities landed where they did, and whether the design fits the system and client — without reading the diff line by line. Use when asked to 'help me understand this PR', 'walk me through this MR', 'explain why this PR is shaped this way', 'grasp a large AI pull request', 'does this PR fit our architecture?', or 'what questions should I ask the author?'. Works on single-repo and multi-repo changes on GitHub or GitLab. Not for line-by-line bug or security code reviews (use review-pr) and not for manual QA test plans (use test-pr-guide)."
metadata:
  author: "Johan Kromhout <johan.kromhout@dawn.tech>"
  version: 0.1.0
---

# Understand PR (WIP)

## Purpose

`review-pr` answers "is the code buggy, insecure, or messy?" This skill answers the other half: **"do I actually understand what was built, does the shape of this change fit our system and client, and can I defend approving it?"**

It replaces line-by-line diff reading on large or complex pull requests — especially AI-assisted or multi-repository changes — with a paced, plain-English walkthrough grounded in verified code evidence behind the scenes.

This skill is **read-first** and **conversational**:

- Never modify repository code.
- Never post PR/MR comments, approve, or request changes unless the user explicitly asks.
- Accept **1 PR/MR by default** and **multiple linked PRs/MRs** when the user supplies them as one logical change set.

## Core Rules

Follow these four rules throughout the session:

1. **Separate human explanation from code evidence.** When explaining a concept or tension in chat, speak in plain English about behavior, responsibilities, and trade-offs — **no file paths, class names, method names, line numbers, or protocol jargon** unless the user specifically asks for them. Do all verification against real code and commit history silently behind the scenes, and attach `path:line` citations only when drafting or posting PR/MR comments (or when asked to verify a detail).
2. **Elicit unwritten project and client rules early.** Code never shows institutional policies, deployment topology, or whether a PR is throwaway POC code versus production foundation. Ask 1–2 short framing questions up front before judging design choices.
3. **One area or tension per turn.** Never dump a full inventory of findings in a single message. Walk through one tension at a time, print the full plain-English explanation clearly before prompting for a decision, and let the user steer depth.
4. **Verify before claiming; never invent author intent.** Check actual code, lockfiles, commit messages, and existing repo docs before asserting a clash or gap. When rationale is inferred from commits or comments rather than stated by the author, label it explicitly as inferred.

## Workflow

### Step 0 — Detect Provider and Gather Context Silently

1. Identify all supplied PR/MR URLs or identifiers (1 to N repositories).
2. Respect the project's saved `aimate:tool-routing` block if present; otherwise use `gh` for GitHub and `glab` for GitLab (falling back to configured MCP tools when a CLI is unavailable).
3. Gather in parallel without printing raw dumps:
   - Each PR/MR's title, description, commits, existing discussions/reviews, and changed file list.
   - Dependency manifests and lockfiles across coupled PRs (check for version drift, forks, or local patches).
   - Existing repository context in the target repo(s): `AGENTS.md`, `README.md`, and relevant architecture, resilience, or decision docs under `docs/`.
   - **Forward hook (author decision ledger):** If the PR description already includes an explicit rationale or decision-ledger section, treat that as the starting hypothesis to test against the code rather than reconstructing intent from scratch.

### Step 1 — Build the Internal Capability Map

Behind the scenes (do not dump raw tables of files), group the change into 3–5 conceptual areas and check for high-leverage tensions:

- **Boundary placement:** Responsibilities duplicated between an application and a shared library, wrappers around narrow library APIs, or unexpected coupling between sub-projects.
- **Swap-out seams and end-state fit:** Temporary POC interfaces or config defaults that may not survive the real target architecture.
- **Drift and contradictions:** Version/pin mismatches across coupled PRs, clashes with existing repo docs or resilience plans, or contradictions inside the PR itself (for example, a "read-only" tool with a documented write side effect).
- **Operational and client impact:** Deployment assumptions (shared vs. isolated sessions, cookie names, rollbacks, backwards compatibility, silent behavior changes when toggling a feature).

### Step 2 — Plain-English Big Picture and Framing Questions

Present a brief, scannable overview with **zero code references**:

1. **What this change actually builds** in 3 short conceptual boxes (what was added, how it is wired or exposed today, and what was explicitly deferred).
2. **1–2 short framing questions** to capture the user's unwritten context:
   - Relevant ownership or deployment rule (e.g., which layer should own shared security checks, or how deployments roll out).
   - The review bar for merging (production foundation vs. experiment/POC).
3. Briefly name the 2–4 tensions you plan to walk through once those rules are clear — without unloading their details yet.

Wait for the user's response before analyzing the tensions.

### Step 3 — Walk Through Tensions One at a Time

For each tension, calibrated against the user's stated rules and review bar:

1. **Verify the exact code behind the scenes** (including upstream dependencies or existing repo plans when relevant) so every claim is factual.
2. **Explain the tension in plain English (zero code references):**
   - State clearly what is **solid as built** (not every area is a problem).
   - Explain the one concrete clash, hidden risk, or open trade-off in terms of system behavior and client/operator impact.
   - Frame the **one concrete question** the reviewer can ask the author or client.
3. Let the user respond: probe deeper, adjust the framing based on domain knowledge they supply, draft/post a PR/MR comment, or move on to the next tension.

### Step 4 — Draft or Post Comments (Only on Request) and Close the Map

- **When the user asks to post a comment on a PR/MR:** Switch from plain-English chat mode to crisp, constructive engineering prose and attach the verified `path:line` and commit references you held back during the walkthrough. Post via `gh pr comment` / `glab mr note` (or the configured fallback) and return the posted comment URL.
- **When all major areas are covered (or the user asks to wrap up):** Present a concise closing map in plain English with three short buckets:
  1. **Solid as built** (what holds up with no action needed).
  2. **Raised with the author / client** (each posted or banked question in one line).
  3. **Mental notes to carry forward** (maintenance boundaries or temporary workarounds worth remembering — and optionally graduating into an ADR once the author replies).

## What This Skill Never Does

- Run a line-by-line bug, style, or security code audit (use `review-pr` / `code-review`).
- Write manual QA test plans or run browser tests (use `test-pr-guide` / `test-pr-e2e`).
- Edit code, fix issues on the branch, or commit changes to the reviewed repository.
- Post comments, approve, or request changes without explicit user instruction.
- Dump raw diffs, file listings, or class-name jargon into the conceptual walkthrough.
