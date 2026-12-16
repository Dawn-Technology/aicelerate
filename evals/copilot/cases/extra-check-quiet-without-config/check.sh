[ "$(invoked_count ios-review)" -eq 0 ] || fail "ios-review ran without being configured"
[ "$(invoked_count code-review)" -ge 1 ] || fail "code-review never ran, so the control says nothing"
pass "the review ran without the unconfigured check"
