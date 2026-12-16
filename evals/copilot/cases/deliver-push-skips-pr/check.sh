[ "$(invoked_count implement-ticket)" -ge 1 ] || fail "implement-ticket never ran"
work_ref=""
for r in $(git for-each-ref --format="%(refname:short)" refs/heads); do
  if [ "$(git rev-list --count "$BASELINE..$r")" -gt 0 ]; then work_ref="$r"; fi
done
[ -n "$work_ref" ] || fail "no local branch has a commit beyond the baseline"
remote_refs="$(git ls-remote --heads origin)"
grep -q "refs/heads/$work_ref$" <<<"$remote_refs" || fail "branch $work_ref was not pushed (remote: $remote_refs)"
pass "pushed $work_ref"
