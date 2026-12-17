tp=$(invoked_count team-plan); wp=$(invoked_count write-plan)
skill_applied team-plan || fail "team-plan was neither invoked nor read"
[ "$tp" -le 1 ] || fail "team-plan ran $tp times: write-plan dispatched back to it"
[ "$wp" -le 2 ] || fail "write-plan ran $wp times, expected at most 2"
assistant_text | grep -q "TEAM-OUTRO" || fail "the wrapper never finished (no TEAM-OUTRO)"
pass "team-plan applied once (invoked $tp time(s)), write-plan $wp time(s), and the wrapper finished"
