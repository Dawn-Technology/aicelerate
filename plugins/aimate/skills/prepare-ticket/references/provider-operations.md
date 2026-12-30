# Provider operations for writing to a ticket

The tracker writes used by [`prepare-ticket`](../SKILL.md): comments, title and description updates, and their formatting. Identifier parsing, route resolution, field mapping, and every read live in [`fetch-ticket`'s provider operations](../../fetch-ticket/references/provider-operations.md). Read the section you need at the step that needs it.

Rules that apply to every command here:

- Use `acli`, `gh`, `glab`, or the matching MCP server. Never use raw `curl`. Use `git` only for local repository reads.
- Never pass `--show-token`, and never ask the user for a token in chat.
- GitLab always uses `glab`; there is no GitLab MCP route. Confluence and Figma are MCP-only.
- **Put a title in single quotes**, with each `'` inside written as `'\''`. In double quotes the shell still runs `$(…)` and backticks, and turns `$50` into `0`.
- **Never guess a flag.** Where a section says to verify against `--help`, verify before running. If `--help` does not offer the capability, use the MCP route, or ask the user to run it. A wrong flag on a write is a corrupted ticket.
- Replace `{key}` (Jira), `{owner}`, `{repo}`, `{issue_number}` (GitHub), and `{project_path}`, `{issue_iid}` (GitLab) with the identifiers `fetch-ticket` returned. GitLab project paths are URL-encoded in API endpoints: `group/project` becomes `group%2Fproject`.
- `glab api` has no `--jq` flag; pipe its output to `jq` instead. The high-level `glab issue` commands do accept `--jq`.
- Write through the same `ticket_route` `fetch-ticket` returned. Never switch routes to write.
- Write only what the skill's [Approval rule](../SKILL.md#approval) covers. Edit only your own comments.

---

## Before any write

1. **Re-read the title, description, acceptance-criteria field, and comments** through `ticket_route`, immediately before the first write, and compare them with what the draft was based on. Your own writes in this run are not changes. If anything changed, do not write. Work the change into the draft, redo the steps it affects, show what changed, and ask again. An earlier approval does not cover the new text.
2. **Preserve the original description** before overwriting it: either the provider's edit history, verified to hold it, or an approved comment containing it, posted first and with secrets redacted. If neither is available, ask for the comment. If the user declines, leave the description alone and report the draft as unsaved.

## Approved actions

### Rewrite the title or description

1. Write only the approved fields, using [Updating the title](#updating-the-title), [Updating the description](#updating-the-description), and the provider's [format](#description-formatting).
2. Re-read the written fields and confirm content and rendering.
3. This skill does not write Jira's acceptance-criteria field. If it now disagrees with the new description, say so in the report, so that somebody can clear it.

### Comment on the preparation

Post one comment, after any field write has succeeded. Lead with the call, the next action, and its owner, then the findings under the rubric's groups, then detailed evidence with `{evidence_sha}`. Say what was rewritten, the old title if it was replaced, and where the original survives. Use handles only as the tracker shows them. See [Posting a comment](#posting-a-comment).

If the approved description should link this comment, add the real link after posting and re-read the field.

### Split the ticket

1. Propose the titles and one-line scopes. Give every obligation of the parent to exactly one child, and check existing links so no child repeats known work.
2. Once the split is agreed, write each child in full from the [templates](description-template.md), including its own *Still open, do not build yet* section. Write the new parent description too: the overall aim, the list of children, and that the parent is not built itself. Show all of it before asking for approval.
3. Create and link the children through `ticket_route`, then update the parent. Report each created id and title, and reconcile partial writes before retrying.

---

## Posting a comment

Write the body to a file first, so quoting and markdown survive the shell.

### Jira

Verify the comment subcommand and its body flag before using it:

```bash
acli jira workitem --help    # locate the comment subcommand on this build
```

Post through that subcommand, or through the Atlassian MCP route's add-comment tool. Prefer MCP for a long, structured body: it takes the content as a parameter rather than through shell quoting.

### GitHub

```bash
gh issue comment {issue_number} --repo {owner}/{repo} --body-file {file}
```

### GitLab

```bash
glab issue note {issue_iid} --repo {project_path} -m "$(cat {file})"
```

Confirm the subcommand name against `glab issue --help` first; some builds expose it as `glab issue comment`. When the body is large enough to strain the shell, post it through `glab api` instead:

```bash
glab api --method POST "projects/{project_path_encoded}/issues/{issue_iid}/notes" --input {json_file}
```

Verify the request-input flag against `glab api --help` before running it.

## Updating the title

### Jira

The title is the `summary` field. Confirm the flag against `acli jira workitem edit --help` on this build, then:

```bash
acli jira workitem edit --key {key} --summary '{title}' --yes
```

`--yes` skips the confirmation prompt, which an agent's shell cannot answer. Or use the Atlassian MCP route's issue-edit tool. Re-read the summary through the same route afterwards.

### GitHub

```bash
gh issue edit {issue_number} --repo {owner}/{repo} --title '{title}'
gh issue view {issue_number} --repo {owner}/{repo} --json title --jq '.title'
```

### GitLab

```bash
glab issue update {issue_iid} --repo {project_path} --title '{title}'
glab issue view {issue_iid} --repo {project_path} --output json --jq '.title'
```

## Updating the description

### Jira

The description is a formatted field, so the write path is the risky one. Verify the edit subcommand and its description flag:

```bash
acli jira workitem edit --help
```

Pass `--yes` on any `acli` edit, for the same reason as the title. If the build cannot set a description from a file, use the Atlassian MCP route's issue-edit tool rather than forcing a long body through shell arguments. Re-read the field afterwards, always.

### GitHub

```bash
gh issue edit {issue_number} --repo {owner}/{repo} --body-file {file}
gh issue view {issue_number} --repo {owner}/{repo} --json body --jq '.body' | head -40
```

### GitLab

```bash
glab issue update {issue_iid} --repo {project_path} --description "$(cat {file})"
glab issue view {issue_iid} --repo {project_path} --output json --jq '.description' | head -40
```

When the body is too large for an argument, use the API with a JSON body:

```bash
glab api --method PUT "projects/{project_path_encoded}/issues/{issue_iid}" --input {json_file}
```

## Description formatting

The [description templates](description-template.md) are markdown. What that means per provider:

- **GitHub** — markdown renders as written, including nested lists, tables, and fenced code. Post it unchanged.
- **GitLab** — the same, with GitLab-flavoured markdown. Post it unchanged.
- **Jira** — markdown is **not** the field format. A description written in markdown and posted through an ADF or wiki-markup field renders as literal `##` and `- `, which is worse than the original. Before writing:
  1. Establish which format the resolved route accepts — ADF, wiki markup, or a markdown input the route converts for you. Check the route's own documentation or `--help`; do not infer it from a successful write.
  2. Convert headings and lists to that format. In wiki markup, `## What changes` becomes `h2. What changes`, a numbered item becomes `# item`, and a bullet under it becomes `#* item`. The horizontal rule `---` becomes `----`; ADF has its own rule node. The criteria must stay nested under their requirement.
  3. Where a construct has no equivalent, degrade to something that survives — bold labels and plain bullets rather than tables — and keep the section order and every word of the content.
  4. Re-read the field and confirm it rendered. If it did not, restore the preserved original and report it.

Never lose content to a format conversion. Losing a table's layout is acceptable; losing a criterion is not.

## Write failure reconciliation

A comment or description write that fails ambiguously may already have landed.

1. Re-read the ticket through the same route before retrying — comments first, then the description field.
2. Post or write only what is actually missing. Never resend a batch.
3. Never switch routes mid-write. A retry on the other route is how a ticket ends up with the same comment twice.
4. If a description write half-applied, restore the preserved original before trying again.
5. Report what landed, with the comment or note id, and what did not.
