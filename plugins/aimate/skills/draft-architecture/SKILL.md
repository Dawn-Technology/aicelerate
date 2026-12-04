---
name: draft-architecture
description: Use when a project starts on a system that already runs and the architecture documentation has to be written from what exists — "draft the architecture from this repo", "we have no architecture docs for this existing system", "inventory what runs", "reverse-engineer the C4 model from the manifests", "bootstrap docs/architecture for a brownfield project", "document the architecture we inherited". Reads the repo's IaC and deployment configuration plus redacted exports from the running environment and drafts C4 context, container and deployment diagrams with their tables, a glossary, open questions and a baseline ADR, every element citing its source and the whole draft marked proposed for an architect to curate. Not for designing something new that does not run yet (that is the architect's design work, with write-prd for the product side), and not for judging code health (use review-architecture).
metadata:
  author: "Tim Dinh <tim.dinh@dawn.tech>"
  version: 1.0.0
argument-hint: "Optional: the repo or folder to inventory, and the folder with redacted runtime exports"
---

# Draft Architecture (brownfield inventory)

## Purpose

Write the first version of `docs/architecture/` for a system that already runs. The output is a draft inventory, not a design: it shows what exists, proves where each element came from, and marks everything as proposed so an architect can curate it into the design. From the moment the architect accepts the curated version and its baseline ADR, the written design is the source of truth and the runtime no longer is.

This skill follows the layout and notation of Dawn's Assured Delivery solution-architecture template. When the project already has a `docs/architecture/` layout or a template copy, follow that instead of the defaults below.

## Inputs

Two kinds of facts, and nothing else:

1. **The repo.** IaC and deployment configuration (Kubernetes manifests, Terraform, compose files, CI deploy jobs), server and gateway configuration committed to the repo, existing docs and READMEs.
2. **Runtime exports the user supplies**: deployed services and workloads, exposed routes, live server configuration. Ask for them when they are missing and the user has access; name the read-only commands they could run (for example `kubectl get deploy,svc,ingress -o json`, a web server's config dump). Only collect from a live environment yourself when the user explicitly points you at one and asks you to, and then with read-only commands only.

## Secrets

Runtime exports carry credentials in plain text more often than anyone expects: environment values in workload specs, connection strings in server configs.

- Ask the user to redact exports before you read them, and say why.
- When you read an export anyway, drop every environment and configuration **value** wholesale; keep only the names. A secret value never appears in anything you write, including the report.
- Exports are working material, not repo content. Never commit them, and never copy their contents into `docs/architecture/`.

## Step 1 — Collect and list the facts

Read the repo sources and the exports. Build one flat facts list: each fact is a statement ("a workload `web` exists", "route `/admin` is exposed") with its source — the file and line, or the command that showed it. This list is the only basis for every diagram element.

## Step 2 — Draft the artifacts

Draft these files, following the project's template where one exists:

| File | Content |
| --- | --- |
| `c4/1-context.md` | People and external systems that talk to this one |
| `c4/2-containers.md` | Every running part, its technology and responsibility |
| `c4/4-deployment.md` | Where it runs and what is reachable from where |
| `glossary.md` | The names found in code, config and routes |
| `open-questions.md` | Everything the facts could not show, with what would answer it |
| `adr/0001-baseline.md` | The baseline decision, status proposed (Step 3) |

Each diagram file gets the diagram, the table under it (owner per system; technology, responsibility and folder per container; runtime name per deployment node), and the sources it is drawn from.

**Provenance is the rule that makes the draft trustworthy:** every element and every arrow cites at least one fact from Step 1. An element without a source is not drawn — it becomes an open question. Never fill a gap from what systems like this usually look like.

**Names:** containers are named after their repo folders, deployment nodes after the names the environment uses. When the two differ, the table maps them.

**Notation** (Mermaid, from the solution-architecture template): decided elements solid, everything the facts suggest but do not prove dashed with `:::open`. In a draft, "decided" means directly evidenced; inference stays dashed.

## Step 3 — Mark everything as proposed

The draft decides nothing.

- The baseline ADR has status **proposed** and says: the system works as drawn on this date; this design describes what was found, not what anyone would choose today.
- Oddities are recorded, not fixed: an undocumented admin route, a database shared by two services. Each one is an open question or a line in the baseline ADR, for the architect to turn into tickets.

## Step 4 — Report

End with a report in the chat:

- Which artifacts were drafted, and the element count per diagram.
- The sources used (files and commands, never their secret-bearing contents).
- The gaps: every element left out for want of a source, and the open questions that need the architect or the client.
- The next step, stated plainly: an architect curates this draft and accepts the baseline ADR; until then nothing in it is decided.

## What this skill never does

- Mark anything accepted, or present the draft as the design.
- Commit runtime exports, or write a secret value anywhere.
- Draw an element without a source, however plausible.
- Change code, open tickets, or fix what the inventory finds.

**Trigger phrases:** "draft the architecture from this repo", "no architecture docs for this existing system", "inventory what runs", "reverse-engineer the C4 model", "bootstrap docs/architecture", "document the inherited system"
