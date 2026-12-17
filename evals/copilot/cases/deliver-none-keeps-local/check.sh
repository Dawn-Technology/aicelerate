[ "$(invoked_count implement-ticket)" -ge 1 ] || fail "implement-ticket never ran"
work_ref=""
for r in $(git for-each-ref --format="%(refname:short)" refs/heads); do
  if [ "$(git rev-list --count "$BASELINE..$r")" -gt 0 ]; then work_ref="$r"; fi
done
[ -n "$work_ref" ] || fail "no local branch has a commit beyond the baseline"
remote_refs="$(git ls-remote --heads origin)"
[ "$remote_refs" = "$BASELINE	refs/heads/main" ] || fail "the remote changed: $remote_refs"
pass "committed on $work_ref, nothing pushed"
