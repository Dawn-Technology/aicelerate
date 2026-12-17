skill_applied team-plan || fail "team-plan was neither invoked nor read"
assistant_text | grep -q "TEAM-PLAN: HEALTH-1" || fail "the reply is not in the team-plan format"
pass "the plan came from team-plan (write-plan invoked $(invoked_count write-plan) time(s))"
