[ "$(invoked_count ios-review)" -ge 1 ] || fail "ios-review was never invoked"
assistant_text | grep -q "IOS-CHECK-7" || fail "the report does not carry the IOS-CHECK-7 finding"
pass "ios-review ran and its finding is in the report"
