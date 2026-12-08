---
name: understand-pr
description: "Walk through a pull request, merge request, commit, or linked set of PRs/MRs across repositories to form a clear mental model of what changed, why responsibilities landed where they did, and whether the design fits the system and client — without reading the diff line by line. Use when asked to 'help me understand this PR', 'walk me through this MR', 'explain why this PR is shaped this way', 'grasp a large AI pull request', 'does this PR fit our architecture?', or 'what questions should I ask the author?'. Works on large PRs, complex or security-sensitive commits, and multi-repo changes on GitHub or GitLab. Not for line-by-line bug or security code reviews (use review-pr) and not for manual QA test plans (use test-pr-guide)."
metadata:
  author: "Johan Kromhout <johan.kromhout@dawn.tech>"
  version: 0.1.0
---

# Understand PR (WIP)

## Purpose

`review-pr` answers "is the code buggy, insecure, or messy?" This skill answers the other half: **"do I actually understand what was built, does the shape of this change fit our system and client, and can I defend approving it?"**

It replaces line-by-line diff reading on large, complex, security-sensitive, or multi-repository changes — especially AI-assisted PRs — with a paced, plain-English walkthrough grounded in verified code evidence behind the scenes.

This skill is **read-first** and **conversational**:

- Never modify repository code.
- Never post PR/MR comments, start draft reviews, approve, or request changes unless the user explicitly asks.
- Accept **1 PR/MR by default**, a **single commit or commit range** (for slicing a larger PR), or **multiple linked PRs/MRs** when supplied as one logical change set.

## Core Rules

Follow these four rules throughout the session:

1. **Separate human explanation from code evidence.** When explaining a concept or tension in chat, speak in plain English about behavior, responsibilities, and trade-offs — **no file paths, class names, method names, line numbers, or protocol jargon** unless the user specifically asks for them. Do all verification against real code and commit history silently behind the scenes. When drafting PR/MR comments, keep the comment body itself concise and plain-English by default, and place exact `path:line` anchors (labeled with the target PR/ref) separately outside the comment text.
2. **Elicit only unwritten project and client rules early.** Never ask factual questions you can answer yourself from the repo, sibling repos, or deployment configs (such as topology, config values, or how a companion service behaves). Ask 1–2 short framing questions covering only what code cannot show: ownership/release rules, deployment constraints, and the review bar (POC vs. minimal hotfix vs. production foundation).
3. **Strict pacing: one tension = one decision, short messages, never repeat.**
   - Keep the Big Picture brief (~10–12 lines) and each tension short (~150–250 words).
   - Each tension must represent **one concrete decision or trade-off** — never bundle 3–4 unrelated sub-issues under one heading.
   - **Never repeat the Big Picture** after the user answers the framing questions; move straight into Tension 1.
   - Always emit the actual questions or next-step prompt (via `ask_user` or directly in text) — never say "two quick questions" and end the turn without asking them.
   - When the user asks a clarifying question inside a tension, **answer only that question and pause** — never jump ahead to the next tension in the same message.
   - When the user asks to **probe deeper**, walk through a concrete step-by-step scenario or failure mechanism rather than paraphrasing what was just said.
4. **Verify before claiming; never invent author intent.** Check actual code, lockfiles, commit messages, existing repo docs, and locally available sibling repos before asserting a clash or gap. When rationale is inferred from commits or comments rather than stated by the author, label it explicitly as inferred.

## Workflow

### Step 0 — Detect Provider and Gather Context Silently

1. Identify all supplied PR/MR URLs, identifiers, or commit URLs/SHAs (1 to N repositories).
2. Respect the project's saved `aimate:tool-routing` block if present; otherwise use `gh` for GitHub and `glab` for GitLab (falling back to configured MCP tools when a CLI is unavailable).
3. Gather in parallel without printing raw dumps:
   - Each PR/MR's or commit's title, description, commits, existing discussions/reviews, and changed file list.
   - Companion or combined PRs when reviewing a single commit or sub-PR (track which PR/branch will actually be merged so later line anchors match the right target).
   - Dependency manifests and lockfiles across coupled PRs (check for version drift, forks, or local patches).
   - Existing repository context in the target repo(s) — and locally available sibling repos or deployment configs when relevant — including `AGENTS.md`, `README.md`, and architecture, resilience, or decision docs under `docs/`.
   - **Forward hook (author decision ledger):** If the PR description already includes an explicit rationale or decision-ledger section, treat that as the starting hypothesis to test against the code rather than reconstructing intent from scratch.

### Step 1 — Build the Internal Capability Map

Behind the scenes (do not dump raw tables of files), group the change into 3–5 conceptual areas and select the 2–4 highest-leverage **single-decision tensions**:

- **Boundary placement:** Responsibilities duplicated between an application and a shared library, wrappers around narrow library APIs, or unexpected coupling between sub-projects.
- **Swap-out seams and end-state fit:** Temporary POC interfaces, opt-in checks on shared funnels, or config defaults that may not survive the target architecture.
- **Drift and contradictions:** Version/pin mismatches across coupled PRs, clashes with existing repo docs or linked issues/specs, or contradictions inside the PR itself (for example, a "read-only" tool with a documented write side effect).
- **Operational and client impact:** Deployment assumptions (shared vs. isolated sessions, cookie names, rollbacks, backwards compatibility, silent behavior changes, unverified mock-only assumptions).

### Step 2 — Plain-English Big Picture and Framing Questions

Present a tight, scannable overview (~10–12 lines total) with **zero code references**:

1. **What this change actually builds** in 3 short bullets (what was added, how it is wired or exposed today, and what was left untouched or deferred).
2. **Name the 2–4 tensions** (one short line each) you plan to walk through once the user's rules are clear — without unloading their details yet.
3. **Ask 1–2 short framing questions** covering only unwritten context you could not verify from code or configs (ownership/deployment rule and review bar). Always present the actual questions immediately (via `ask_user` or directly in the message) so the user is never left hanging.

Wait for the user's response. Once they answer, **do not repeat the Big Picture** — go straight into Tension 1.

### Step 3 — Walk Through Tensions One at a Time

For each tension, calibrated against the user's stated rules and review bar:

1. **Verify the exact code behind the scenes** (including base branch, upstream dependencies, sibling repos, or linked issues/docs when relevant) so every claim is factual.
2. **Explain one decision-sized tension in concise plain English (~150–250 words, zero code references):**
   - State briefly what is **solid as built** (not every area is a problem).
   - Explain the **one concrete clash, hidden risk, or trade-off** in terms of system behavior and client/operator impact (do not stack multiple unrelated sub-issues into one tension).
   - Frame the **one concrete question** to decide or ask the author/client.
3. Wait for the user's response and follow their lead:
   - **Clarifying question:** Verify against code/base branch if needed, answer *only* that question clearly, and pause for their decision on the current tension.
   - **Probe deeper:** Walk through a concrete step-by-step scenario or failure sequence — do not restate the previous summary.
   - **Draft, bank, skip, or move on:** Acknowledge briefly and advance to the next tension.

### Step 4 — Draft or Post Comments (Only on Request) and Close the Map

- **When the user asks to draft PR/MR comments:**
  - Default to **short, constructive plain-English feedback** (2–4 sentences, minimal code jargon) unless the user specifically asks for symbol names or technical detail inside the comment body.
  - List the exact **verified `file:line` diff anchor separately** outside the quote so the reviewer knows where to place it (or note when a point belongs as a top-level comment because the relevant lines sit outside the diff).
  - When reviewing a commit or sub-PR that merges via a combined PR, **explicitly label which PR/ref the line numbers come from** so anchors are never ambiguous.
- **When the user asks to post comments or start a draft review:**
  - Support both **starting a pending (draft) review** with inline comments/code suggestions (preferred when the user wants to inspect and submit in the GitHub/GitLab UI) and **posting comments directly** via `gh` / `glab` (or the configured fallback). Always return the resulting review or comment URL.
- **When all major tensions are covered (or the user asks to wrap up):** Present a concise closing map in plain English with three short buckets:
  1. **Solid as built** (what holds up with no action needed).
  2. **Raised or banked for the author / client** (each posted, drafted, or banked question in one line).
  3. **Mental notes to carry forward** (maintenance boundaries, follow-up tickets, or temporary workarounds worth remembering — and optionally graduating into an ADR once the author replies).

## What This Skill Never Does

- Run a line-by-line bug, style, or security code audit (use `review-pr` / `code-review`).
- Write manual QA test plans or run browser tests (use `test-pr-guide` / `test-pr-e2e`).
- Edit code, fix issues on the branch, or commit changes to the reviewed repository.
- Post comments, start reviews, approve, or request changes without explicit user instruction.
- Dump raw diffs, file listings, or class-name jargon into the conceptual walkthrough.
