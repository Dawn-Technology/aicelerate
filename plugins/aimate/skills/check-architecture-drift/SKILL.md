---
name: check-architecture-drift
description: Use when the question is whether the written design still matches the running environment: "check for architecture drift", "does docs/architecture still match what runs", "compare production with the C4 diagrams", "what runs that is not in the design", "drift check before go live", "is the deployment diagram still accurate". Compares the design's container and deployment tables with the repo's IaC and redacted runtime exports, both directions, and reports every difference as a ticket candidate with a proposed architecture-gate color. It changes nothing on either side. Not for reviewing code health (use review-architecture), not for checking whether a planned change fits the design (that is the architecture gate, before building), and not for IaC-vs-cloud state drift (use the IaC tool's own plan or drift command).
metadata:
  author: "Tim Dinh <tim.dinh@dawn.tech>"
  version: 1.0.0
argument-hint: "Optional: the environment name, and the folder with redacted runtime exports"
---

# Check Architecture Drift

## Purpose

The architecture gate sees changes that come through pull requests. It cannot see a change made by hand in an environment, a configuration that grew outside the repo, or a route that was opened and never drawn. This skill finds that drift by comparing the design with the environment, and hands every difference back as a ticket candidate. A person decides which side changes; the skill changes neither.

It assumes a design kept as Dawn's Assured Delivery solution-architecture template keeps it: `docs/architecture/` with tables under `c4/2-containers.md` and `c4/4-deployment.md`. Any design with a list of containers and deployment nodes works.

## Inputs

1. **The design**: the tables in `c4/2-containers.md` and `c4/4-deployment.md`, and the diagrams they sit under. Elements marked open or proposed (dashed, `:::open`, an ADR still proposed) are expected to be absent from the environment; do not report them as drift.
2. **The repo's IaC**: manifests, Terraform, compose files, CI deploy jobs, committed server configuration.
3. **Runtime exports the user supplies**: deployed workloads and services, exposed routes, live server configuration. Ask for them when they are missing and name the read-only commands that produce them (for example `kubectl get deploy,svc,ingress -o json`, a web server's config dump). Only collect from a live environment yourself when the user explicitly points you at one and asks you to, and then with read-only commands only.

## Secrets

Runtime exports and committed manifests both carry credentials in plain text: environment values in workload specs, connection strings, tokens.

- Ask the user to redact exports before you read them, and say why. In a run where nobody can answer, proceed under the rules below and say so in the report.
- A secret **value** never appears in anything you write, whatever source it came from (export, manifest or config). Non-secret values remain citable facts: a host, a port, a route, a database name prove what talks to what. From a mixed value such as a connection string, keep the non-secret parts and state that the credential is redacted.
- Exports are working material, not repo content. Never commit them, and never quote a secret-bearing line as evidence; cite the source and the element name instead. The same goes for the repo's IaC: cite the line that defines an element, never a line that holds a credential.

## Step 1 — Build the two lists

From the design, list every decided container and deployment element with its name and, where the table maps one, its runtime name. From the IaC and the exports, list what actually runs: workloads, services, data stores, exposed routes, external endpoints called.

Match by name, using the mapping in the tables. An element that matches on both sides and agrees is done.

## Step 2 — Compare both directions

- **Runs but is not drawn**: a workload, store, route or external call in the environment or IaC that no decided element covers.
- **Drawn but does not run**: a decided element with no counterpart in the facts.

For the second direction, check the facts before calling it drift: an export that did not cover that environment, a route behind a gateway the export missed, a workload kind (a CronJob, a Job) the export's command cannot show. When the facts may be incomplete, say so in the finding instead of guessing which side is wrong, and name the read-only command that would close the gap.

Something that runs with no manifest in the repo is a second gap inside the same finding: the remediation is then not only "draw it" but "bring it into the repo, or remove it". Say which gap the evidence shows.

## Step 3 — Report findings as ticket candidates

Fix nothing on the spot, however small, and change nothing on either side. One finding per element, covering everything observed about it (its workload, service and route are one finding, not three):

```text
Finding: <element> — <runs undrawn | drawn but not found>
Evidence: <file:line, or the export and element name>
Proposed gate color: <orange | red | none (facts may be incomplete)>
Suggested ticket: <one line>
```

Proposed colors follow the architecture gate: something that runs undrawn is at least **orange** (the design must change or the thing must go); a route newly reachable from outside, a new external system, or customer data in a new place is **red**. When the evidence only suggests a red criterion, propose orange and say what, if confirmed, makes it red. "Drawn but not found" with possibly incomplete facts gets `none (facts may be incomplete)`, with the command that would settle it.

A problem that is not drift (plain-text credentials in a committed manifest, say) may be mentioned, marked as out of scope for this check; it is never fixed and never colored.

End with a short report in the chat (write a file or tracker tickets only when asked): the environment checked, the counts per direction, the findings, and the note that each finding is a ticket for the gate, where an architect or the team decides whether the design or the environment changes.

## What this skill never does

- Edit the design, the IaC, or the environment, or "correct" a diagram to match what runs.
- Decide which side is wrong.
- Commit runtime exports, or write a secret value anywhere.
- Judge code health, review a PR, or gate a planned change.

**Trigger phrases:** "check for architecture drift", "does the design still match what runs", "compare the environment with the diagrams", "drift check before go live", "is docs/architecture still accurate"
