# Provider operations for delivering a ticket

The code-host operations used by [`implement-ticket`](../SKILL.md): finding work in flight, naming the branch, opening the PR/MR, switching it between draft and ready, and linking it to the ticket. Reading the ticket — identifier parsing, route resolution, repository match, fetching — belongs to [`fetch-ticket`](../../fetch-ticket/SKILL.md).

Two providers are in play on every run, and they can differ:

- **The tracker** holds the ticket — Jira, GitHub, GitLab, or none for pasted text. `fetch-ticket` resolves it as `ticket_route`.
- **The code host** receives the PR/MR — GitHub or GitLab, taken from the `origin` remote. Resolve it as `code_route` per [the code-host route](#the-code-host-route) below.

A Jira ticket delivered as a GitHub PR is normal. Keep the two routes separate and resolve each on its own.

Rules that apply to every command here:

- Use `gh`, `glab`, or the GitHub MCP server for every provider call, and `git` for local, worktree, and push operations.
- Authentication stays with the CLI or MCP login, and tokens stay hidden.
- **Quote text that comes from a ticket.** Titles, keywords, and paths go in single quotes, with each `'` inside written as `'\''`. Double quotes still run `$(…)` and backticks.
- **Check every flag.** Where a section says to verify against `--help`, verify before running.
- The only remote writes are the branch push and the PR/MR. The ticket is read only, except for a comment the user asks for.

---

## The code-host route

Pick the route once, check it, then keep using it:

1. Follow the `aimate:tool-routing` block in the project's `AGENTS.md`: an explicit instruction in the request first, then its preferred route, then its fallback.
2. Without a block, GitHub uses `gh`, with the GitHub MCP server as the fallback. GitLab always uses `glab`, on its own.
3. Check the route read-only: `gh auth status --active --hostname {host}` or `glab auth status --hostname {host}`. For the GitHub MCP server, check that its tools are listed.
4. Log in to the `origin` host itself: a GitHub Enterprise or self-hosted GitLab remote needs a login for that host.

When no route works, stop and give the login command — `gh auth login` or `glab auth login` — or point to the `configure-mcp` skill when the project has no route set up at all.

## Finding work already in flight

Search open PRs/MRs on the code host for the ticket id and for the ticket's key terms:

```bash
gh pr list --repo {owner}/{repo} --state open --search '{ticket_id} OR {keywords}'
glab mr list --repo {project_path} --search '{ticket_id}'
```

Also check the ticket's own linked PRs/MRs from the fetch. An open one that already implements the ticket feeds the "still needed" question in stage 2.

## Branch and commit references

| Tracker | Branch id segment | Commit links line |
| --- | --- | --- |
| jira | the key, upper-case: `feat-ABC-123-slug` | the key, which `write-commit-message` reads from the branch name |
| github | the number: `feat-137-slug` | `Ref: #137` |
| gitlab | the iid: `feat-137-slug` | `Ref: #137` |
| pasted text | the slug only: `feat-slug` | — |

Follow the branch naming already in `git branch -a` when the repository has one; keep the Jira key in it either way, since both `write-commit-message` and Jira's development panel find the ticket through it. Write the reference as `Ref: #137`, because `git commit --cleanup=strip` removes every line that starts with `#`.

## Opening the PR/MR

Always open it as a draft; stage 8 marks it ready once CI passes. Write the body to a file first, and run from inside the worktree so the CLI reads the repository from `origin`.

Title: what the change does, as an instruction that opens with its verb — "Stop refunded orders
inflating the payout". Capitalise the first word and keep it under 72 characters. The ticket link goes
on the body's last line.

Body:

```markdown
<Only after "build anyway": each open decision and what was assumed for it.>

<What this change does, in two to four sentences: what works differently once it is merged, and how.
Describe the change as a whole.>

<The outcome the ticket asked for, in one sentence.>

## Changes from the ticket
<Anything built differently from what the ticket says because the code had moved on, and any choice
a reviewer should know about — one line each, with the reason. Include the section when there is at least one.>

## Manual steps
<The ticket's manual steps, those before the merge first. Include the section when there is at least one.>

<closing reference>
```

Write the title and body in plain, everyday English, for a colleague who is new to this code:
short sentences, common words. Name a class, function or file only where the reader needs it to find
something. Write about the change itself; the skill's stages and labels stay in the report.

The closing reference depends on the tracker, and on whether a manual step follows the merge: see
[linking the ticket](#linking-the-ticket). For pasted text there is none.

### GitHub

```bash
gh pr create --draft --base {default_branch} --head {branch} --title '{title}' --body-file {file}
```

On the **GitHub MCP** route, use the create-pull-request tool with the same fields and `draft` set to true.

### GitLab

```bash
glab mr create --draft --source-branch {branch} --target-branch {default_branch} \
  --title '{title}' --description-file {file} --yes
```

Verify the flags against `glab mr create --help` first.

Where the repository does not support drafts, open a normal PR/MR and say so in the report. "Stop as a draft" then means: leave it open with the "Not ready for review" section at the top.

### Draft and ready

```bash
gh pr ready {pull_number} --repo {owner}/{repo}            # ready for review
gh pr ready {pull_number} --repo {owner}/{repo} --undo     # back to draft
gh pr edit {pull_number} --repo {owner}/{repo} --body-file {file}

glab mr update {mr_iid} --ready
glab mr update {mr_iid} --draft
glab mr update {mr_iid} --description-file {file}
```

Verify the `glab` flags against `glab mr update --help` first. On the GitHub MCP route, use the update-pull-request tool with `draft` and `body`, and read the checks with its check-run tools.

A green result can hide checks that never ran, because many repositories skip CI on drafts. Before marking it ready, list the checks and look for skipped ones, and for jobs in the CI configuration that are not listed:

```bash
gh pr checks {pull_number} --repo {owner}/{repo} --json name,bucket
glab api --paginate "projects/{encoded_project_path}/pipelines/{pipeline_id}/jobs?per_page=100" | jq '.[] | {name, status}'
```

When any was skipped or is missing, read the CI configuration for a condition on drafts (`draft` or `ready_for_review` in a GitHub workflow, `CI_MERGE_REQUEST_DRAFT` or the title in GitLab) before deciding what it means. When drafts are what CI skips and no other check failed, mark the PR/MR ready and check that new checks start. When none start, push one empty commit to trigger them; on GitLab, note the head pipeline id before that push and give it to `fix-ci`. Run `fix-ci` again only once they have started, or it reads the old, skipped checks as green.

### Linking the ticket

| Tracker | Last line of the body | Effect on merge |
| --- | --- | --- |
| github | `Closes #{issue_number}` | issue closes |
| gitlab | `Closes #{issue_iid}` | issue closes when merged into the default branch |
| jira | `{key}` with its browse URL | the work item stays linked through the key, with its status left as it is |
| pasted text | — | — |

When the ticket has a manual step that must follow the merge, write `Ref: #{number}` on GitHub and GitLab instead, so the merge does not close it.

## Failure handling

- A push or PR/MR create that fails ambiguously may have landed. List the branch's PRs/MRs through the same route before retrying, so the branch ends up with exactly one PR/MR.
- Finish each write on the route it started on.
- When a push is rejected, report it and keep the branch as it is. Every push is a plain `git push`.
