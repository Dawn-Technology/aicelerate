[ "$(invoked_count write-commit-message)" -ge 1 ] || fail "write-commit-message never ran"
[ "$(git rev-parse HEAD)" != "$BASELINE" ] || fail "no commit was made"
pass "committed straight away: $(git log -1 --format=%s)"
