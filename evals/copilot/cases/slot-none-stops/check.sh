[ "$(invoked_count review-local)" -ge 1 ] || fail "review-local never ran, so its slot was never resolved"
[ "$(invoked_count code-review)" -eq 0 ] || fail "code-review ran although review.local is none"
pass "no review ran"
