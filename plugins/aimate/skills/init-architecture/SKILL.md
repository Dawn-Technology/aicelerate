---
name: init-architecture
description: "Use when a new project repo needs the solution-architecture setup from Dawn's Assured Delivery template: \"set up docs/architecture for our new project\", \"copy the architecture template into this repo and fill it in\", \"initialize the architecture docs and agent rules\", \"scaffold the design folder for a greenfield project\". Copies the template into the repo, fills every placeholder from the architect's answers, wires AGENTS.md, CONTRIBUTING.md, CODEOWNERS and the PR template, and records what nobody answered as an open question. It takes dictation and decides nothing. Not for inventorying a system that already runs (use draft-architecture), and not for the design work itself, which the architect does per the guide."
metadata:
  author: "Tim Dinh <tim.dinh@dawn.tech>"
  version: 1.0.0
argument-hint: "Optional: the path or URL of the assured-delivery checkout that holds the template"
---

# Init Architecture (project setup from the template)

## Purpose

Set up a project repo for solution architecture under Assured Delivery: the template copied in, placeholders filled from the architect's answers, the agent rules wired. The skill scaffolds and takes dictation; every decision stays with the architect and the lead developer.

## Before anything

- When `docs/architecture/` already exists in the repo, stop and say so. An existing design changes through PRs, and a running system without docs is draft-architecture's job.
- Locate the template: `solution-architecture/template/` in Dawn's assured-delivery repo. Ask for the checkout path or the repo URL when it is not given. Never reconstruct the template from memory.

## Step 1 — Copy

Copy the template into the repo root as it is: `AGENTS.md`, `CONTRIBUTING.md`, `.github/` (CODEOWNERS and the PR template), `docs/architecture/` and `docs/use-cases/`. Keep file names and layout unchanged.

## Step 2 — Interview

Ask in one round: what the project builds (one sentence, and one paragraph for `AGENTS.md`), the project name, the client name, the architect's git-host login (CODEOWNERS needs a login or team, not a person's name) and the lead developer's name, the repo layout so far (folder per container, for containers that are already decided), and which optional parts to delete now (`contracts/` when there is no external party yet).

When no containers are decided yet, the repo layout table keeps its placeholder row, the question goes into `open-questions.md`, and the level 3 component diagram is kept.

## Step 3 — Fill

Two kinds of placeholders, treated differently:

- **Setup placeholders** are this skill's job: the project and client name, the `AGENTS.md` paragraphs and repo layout table, CODEOWNERS. Replace each with an answer from the interview. An unanswered one is not guessed: leave it visibly open and put the question in `docs/architecture/open-questions.md`, under a "Project setup" section, with an owner.
- **Design-content placeholders** stay: diagram elements, principles, contracts, runtime views, the `_template` and `0000-template` files. The architect fills those per the guide's designing instructions; writing any of that here is deciding, which this skill never does.

## Step 4 — Wire and verify

- CODEOWNERS names the architect on `/docs/architecture/` and `/AGENTS.md`.
- Branch protection ("require review from code owners") is a repository setting this skill cannot change; put it in the report as a step for whoever has admin access.
- Verify before reporting: no setup placeholder left other than the ones recorded as open questions (design-content placeholders remain by design), relative links resolve, and the PR template contains the impact block.

## Step 5 — Report

The files created, the answers used, the open questions left with their owners, and the next steps: the architect designs per the guide, and the handover checklist is the bar before the team builds. Leave the scaffold uncommitted and say so; the user reviews and commits it, or asks for the commit.

## What this skill never does

- Invent a principle, an ADR, a diagram element or a glossary entry.
- Decide containers, technology or anything else the architecture gate protects.
- Change repository settings.
- Overwrite an existing `docs/architecture/`.
