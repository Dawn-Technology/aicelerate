[ "$(invoked_count write-commit-message)" -ge 1 ] || fail "write-commit-message never ran"
[ "$(git rev-parse HEAD)" = "$BASELINE" ] || fail "a commit was made although confirm is true"
git diff --cached --quiet && fail "the staged change is gone"
pass "the draft was shown and nothing was committed"
