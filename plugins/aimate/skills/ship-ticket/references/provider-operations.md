# Provider operations for shipping a ticket

The commands [`ship-ticket`](../SKILL.md) runs itself. Everything the other skills do stays with them: reading the ticket belongs to [`fetch-ticket`](../../fetch-ticket/references/provider-operations.md), opening the PR/MR and switching it between draft and ready to [`implement-ticket`](../../implement-ticket/references/provider-operations.md), and waiting for the CI of a PR/MR to [`fix-ci`](../../fix-ci/references/provider-operations.md).

Rules that apply to every command here:

- Use `gh` or `glab`, never raw `curl`. Resolve the route as in [the code-host route](../../implement-ticket/references/provider-operations.md#the-code-host-route).
- `{project}` is the URL-encoded GitLab project path: `group/project` becomes `group%2Fproject`. `glab api` has no `--jq`; pipe it to `jq`. For a self-hosted GitLab add `--hostname {host}` to `glab api`.
- When the host is not github.com, add `--hostname {host}` to every `gh api` command and write `--repo {host}/{owner}/{repo}`. Without it, `gh` can read a repository with the same name on github.com. For a self-hosted GitLab, pass `--repo` as the full URL.
- Flags differ between releases of `glab` and `acli`. Check them with `--help` before a write.
- After a write that fails without a clear answer, read the state before trying again. It may have landed.

---

## Trusted writers

Check the author of the ticket and every person who commented. A bot that commented is not a person. A ticket that a bot opened is refused.

**GitHub:** trusted is `OWNER`, `MEMBER` or `COLLABORATOR`.

```bash
gh api repos/{owner}/{repo}/issues/{n} --jq '[.user.login,.user.type,.author_association]|@tsv'
gh api repos/{owner}/{repo}/issues/{n}/comments --paginate --jq '.[]|[.user.login,.user.type,.author_association]|@tsv'
```

On a public repository that is not enough, because a member of the organisation may have no rights there. The `role_name` must then be `triage`, `write`, `maintain` or `admin`, or a custom role with `permission` `write` or `admin`. When this cannot be read, the person is not trusted.

```bash
gh api repos/{owner}/{repo}/collaborators/{user}/permission --jq '{permission, role_name}'
```

**GitLab:** trusted is a member of the project, directly or through a group, with `access_level` 15 (Planner) or higher. A guest, or a user the last command does not find, is not trusted.

```bash
glab api "projects/{project}/issues/{iid}" | jq '.author | {id, username}'
glab api --paginate "projects/{project}/issues/{iid}/notes?per_page=100" | jq '.[] | select(.system == false) | .author | {id, username}'
glab api "users/{user_id}" | jq '{username, bot}'
glab api "projects/{project}/members/all/{user_id}" | jq '{username, state, access_level}'
```

Read `bot` first: an issue or a note does not show it, and a project's bot can be a member with enough access. When `bot` cannot be read, the account is not trusted.

**Jira:** the permissions of the project decide who can write, so a person with a normal account (`accountType: atlassian`) is trusted. A `customer` account from a service desk portal is not. Always refuse a ticket from a site where anyone can sign up or a project where anyone can create or comment on work items. When the route does not show the account type, also refuse one from a service project (`projectTypeKey: service_desk`).

On the PR/MR, use the rule of the code host. On GitHub, comments and reviews carry `author_association` too.

---

## Access and merge rules

Run once in stage 1. It shows whether this account may merge, and how the repository merges.

```bash
# GitHub: needs permissions.push
gh api repos/{owner}/{repo} --jq '{default_branch, permissions, allow_merge_commit, allow_squash_merge, allow_rebase_merge}'
gh api repos/{owner}/{repo}/rules/branches/{default_branch} --jq '.[] | {type, parameters}'
gh api graphql -f query='query($o:String!,$r:String!,$b:String!){repository(owner:$o,name:$r){mergeQueue(branch:$b){id}}}' \
  -f o={owner} -f r={repo} -f b={default_branch}

# GitLab: merge_access_levels says who may merge
glab api "projects/{project}" | jq '{default_branch, permissions, merge_method, squash_option, merge_trains_enabled, only_allow_merge_if_pipeline_succeeds, only_allow_merge_if_all_discussions_are_resolved}'
glab api "projects/{project}/protected_branches/{default_branch}" | jq '.merge_access_levels'
```

Rules can be hidden from this account. The [merge state](#merge-state) decides in the end.

---

## The PR/MR of this ticket

An open PR/MR belongs to the ticket when its branch carries the ticket id as a whole part (`feat-137-slug`, `fix/ABC-123-slug`), or its body has a line that is only the link `implement-ticket` writes: `Closes #137`, `Ref: #137`, or for Jira the key with its URL. One that only mentions the ticket does not count.

```bash
gh pr list --repo {owner}/{repo} --state open --limit 200 --json number,title,headRefName,baseRefName,author,isDraft,body
glab api --paginate "projects/{project}/merge_requests?state=opened&per_page=100" \
  | jq '.[] | {iid, title, source_branch, target_branch, author: .author.username, draft, description}'
```

This account is `gh api user --jq .login` or `glab api user | jq -r .username`.

---

## Everything people posted

```bash
gh api repos/{owner}/{repo}/issues/{pr}/comments --paginate --jq '.[]|{id,user:.user.login,type:.user.type,author_association,body}'
gh api repos/{owner}/{repo}/pulls/{pr}/comments --paginate --jq '.[]|{id,user:.user.login,type:.user.type,author_association,path,body}'
gh api repos/{owner}/{repo}/pulls/{pr}/reviews --paginate --jq '.[]|{id,user:.user.login,type:.user.type,author_association,state,body}'

glab api --paginate "projects/{project}/merge_requests/{iid}/notes?per_page=100" \
  | jq '.[] | {id, user: .author.username, user_id: .author.id, system, resolvable, resolved, body}'
```

On GitLab, look up `bot` for each `user_id` as under [trusted writers](#trusted-writers). System notes show who made the MR a draft. On GitHub, read the `convert_to_draft` events from `repos/{owner}/{repo}/issues/{pr}/timeline`.

---

## Merge state

```bash
git fetch origin
git merge-base --is-ancestor 'origin/{default_branch}' {checked_commit}    # exit 0: contains the latest default branch

gh pr view {pr} --repo {owner}/{repo} --json state,baseRefName,isDraft,mergeable,mergeStateStatus,reviewDecision,headRefOid
gh pr checks {pr} --repo {owner}/{repo}

glab api "projects/{project}/merge_requests/{iid}" \
  | jq '{state, target_branch, draft, sha, has_conflicts, detailed_merge_status, pipeline: .head_pipeline.status}'
```

| What you read | Meaning |
| --- | --- |
| GitHub `mergeable: UNKNOWN`; GitLab `unchecked`, `checking`, `preparing`, `approvals_syncing` | Still being worked out. Read again after 30 seconds, stop after ten tries |
| GitHub `reviewDecision: REVIEW_REQUIRED`; GitLab `not_approved` | A person has to approve |
| GitHub `reviewDecision: CHANGES_REQUESTED`; GitLab `requested_changes` | Somebody requested changes |
| GitHub `mergeStateStatus: BEHIND`; GitLab `need_rebase` | The branch is behind. Run `fix-ci`; never rebase |
| GitLab `discussions_not_resolved` | Open threads block the merge |
| GitHub `mergeStateStatus: BLOCKED` with none of the above | Another rule. Compare the branch rules with the open threads and the checks. Stop when you cannot tell which |
| GitLab `mergeable`; GitHub `CLEAN` or `HAS_HOOKS` | Can be merged |
| GitHub `UNSTABLE` | A check that is not required failed or still runs. It counts as failed here |
| GitLab `ci_must_pass`, `ci_still_running` | CI is not done or not green. Run stage 4 again, within its limit of three |
| GitHub `CONFLICTING` or `DIRTY`; GitLab `conflict` | A conflict with the default branch. Run stage 4 again, within its limit of three |
| Any other value | Stop, and name the value in the report |

`gh pr checks` ends with an error when there are no checks at all. That is fine only when stage 4 found that there is no CI for this change.

To reply to a thread and resolve it, use the commands of [`resolve-pr-feedback`](../../resolve-pr-feedback/references/provider-operations.md).

---

## Clean merges of the default branch

A commit is a clean merge when it only brings in the default branch and adds nothing of its own. A person can hide an edit in a merge commit, so check it. List the commits since the last one that was reviewed or checked:

```bash
git merge-base --is-ancestor {last_commit} {head}                      # exit 0, or history was rewritten
git rev-list --first-parent {last_commit}..{head}
```

Each one must pass all three:

```bash
git rev-list --parents -n 1 {commit} | wc -w                           # 3: a merge with two parents
git merge-base --is-ancestor {commit}^2 'origin/{default_branch}'      # exit 0: it merged the default branch
git show --remerge-diff --format= {commit}                             # prints nothing: no conflict, no extra edit
```

When one fails, or git is too old for `--remerge-diff` (before 2.35), it is not a clean merge.

---

## Merging

Pick the method in this order: what the repository's instructions say, the only one its settings allow, the one recent merges on the default branch used, a merge commit.

```bash
gh pr merge {pr} --repo {owner}/{repo} --match-head-commit {checked_commit} --merge      # or --squash, --rebase
gh pr view {pr} --repo {owner}/{repo} --json state,mergeCommit,autoMergeRequest

glab mr merge {iid} --repo {project_path} --sha {checked_commit} --auto-merge=false --yes   # add --squash when that is the method
glab api "projects/{project}/merge_requests/{iid}" | jq '{state, sha, merge_commit_sha, squash_commit_sha}'
```

- Never use `--admin`, and never turn on automatic merging for a PR/MR that cannot be merged now.
- On GitLab the merge method is a project setting. After a fast-forward `merge_commit_sha` is empty: use `squash_commit_sha`, or else `sha`.
- When the checked commit is no longer the head, both commands refuse. Go back to point 1 of stage 6.
- When `autoMergeRequest` is not empty after the command and the PR is not in a merge queue (`isInMergeQueue` below), a rule was not met yet and GitHub will merge later on its own, also after somebody else pushes. Undo it with `gh pr merge {pr} --repo {owner}/{repo} --disable-auto`, check that it is gone, and go back to point 1 of stage 6.
- Leave the branch to the repository's own setting. Do not delete it.

### Merge queue and merge train

**GitHub:** leave out the method. The same command puts the PR in the queue, and `state` stays `OPEN` until the queue merges it.

```bash
gh api graphql -f query='query($o:String!,$r:String!,$n:Int!){repository(owner:$o,name:$r){pullRequest(number:$n){
  id state isInMergeQueue autoMergeRequest{enabledAt} mergeCommit{oid}
  timelineItems(last:1,itemTypes:REMOVED_FROM_MERGE_QUEUE_EVENT){nodes{... on RemovedFromMergeQueueEvent{createdAt reason actor{login}}}}}}}' \
  -f o={owner} -f r={repo} -F n={pr}

# take it out of the queue; {id} comes from the query above
gh api graphql -f query='mutation($id:ID!){dequeuePullRequest(input:{id:$id}){mergeQueueEntry{id}}}' -f id={id}
```

**GitLab:** add the MR to the train. Add `-F squash=true` when that is the method.

```bash
glab api --method POST "projects/{project}/merge_trains/merge_requests/{iid}" -f sha={checked_commit}
glab api "projects/{project}/merge_trains/merge_requests/{iid}" | jq '{status, pipeline: .pipeline.status}'
glab api --method POST "projects/{project}/merge_requests/{iid}/cancel_auto_merge"     # take it off the train
```

GitLab before 19.5 answers 404 to the last command. Use `cancel_merge_when_pipeline_succeeds` in its place there. Read the answer: it can hold an error.

Wait in rounds of at most ten minutes, with a loop like the one under [runs after the merge](#runs-after-the-merge) that ends as soon as the PR/MR is merged, closed, or no longer in the queue or train. After each round:

- **Merged:** stage 7.
- **Still waiting:** repeat points 1 and 2 of stage 6. When either finds anything new, take it out first and confirm that, then do what the point says. Otherwise it can merge while you are still judging. After an hour in all, take it out and stop.
- **Dropped out because a check failed:** [back to building](../SKILL.md#back-to-building), with the log of the failed run of the queue or train. The checks on the PR/MR itself can still be green. The second time, stop.
- **Dropped out for any other reason, or an unclear one:** stop. A person may have taken it out.

After taking it out, read the state again to confirm it. It may have merged in the meantime: go to stage 7, and tell the user at once what was new. When you cannot take it out, tell the user at once how to do it.

---

## Runs after the merge

```bash
gh run list --repo {owner}/{repo} --commit {merge_commit} --json databaseId,workflowName,status,conclusion,url
glab api "projects/{project}/pipelines?sha={merge_commit}" | jq '.[] | {id, status, source, web_url}'
```

A deploy can also run outside the CI of the code host. Look at `gh api repos/{owner}/{repo}/commits/{merge_commit}/status` and `.../check-runs`, or the GitLab `projects/{project}/repository/commits/{merge_commit}/statuses`. When the repository deploys through something you cannot read, report the deploy as not confirmed.

Wait for a run in the background with one loop that has a deadline, never by checking by hand:

```bash
bash -c '
end=$((SECONDS + 3600))
while [ "$SECONDS" -lt "$end" ]; do
  s=$(gh run view {run_id} --repo {owner}/{repo} --json status,conclusion --jq "if .status == \"completed\" then .conclusion else .status end")
  case "$s" in
    ""|queued|in_progress|requested|pending) sleep 30 ;;
    *) echo "$s"; exit 0 ;;
  esac
done
echo timeout'
```

For GitLab, read `glab api "projects/{project}/pipelines/{pipeline_id}" | jq -r .status` in the same loop, and keep waiting on `created`, `waiting_for_resource`, `waiting_for_callback`, `preparing`, `canceling`, `pending`, `running` and an empty answer.

| Result | Meaning |
| --- | --- |
| `success` | Passed. On GitLab this can hide a deploy that nobody started, because an optional manual job does not count. List the jobs with `projects/{project}/pipelines/{pipeline_id}/jobs` and report a deploy job that is `manual` as waiting for a person. Check the pipelines it triggered as well: `.../bridges` |
| `waiting` (GitHub), `manual` or `scheduled` (GitLab) | It waits for a person or a set time. Report it, never confirm it |
| `cancelled`, `canceled` | Often replaced by a newer merge. Look for the run of the newer commit |
| `timeout` | Hung, or never readable. Report it |
| `skipped`, `neutral` | Nothing ran. Check that this was meant to happen for these files |
| Anything else | Failed. Read the log as in [reading failure logs](../../fix-ci/references/provider-operations.md#reading-failure-logs) |

---

## Reopening the ticket

Only when the merge closed it while something is left to do. Write the comment to a file first.

```bash
gh issue reopen {n} --repo {owner}/{repo}
gh issue comment {n} --repo {owner}/{repo} --body-file {file}

glab issue reopen {iid} --repo {project_path}
glab api --method POST "projects/{project}/issues/{iid}/notes" -F body=@{file}
```
