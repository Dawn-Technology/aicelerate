# Helpers for check.sh. EVENTS points at the session's events.jsonl.

# Skill names from the skill.invoked events, one per line, without "aimate:".
invoked_skills() {
  [ -f "${EVENTS:-}" ] || return 0
  grep '"type":"skill.invoked"' "$EVENTS" \
    | grep -oE '"(skillName|name)":"[^"]*"' \
    | sed -E 's/^"[A-Za-z]+":"(aimate:)?//; s/"$//' || true
}

# How often skill $1 was invoked.
invoked_count() { invoked_skills | grep -cx "$1" || true; }

# Every assistant message the session produced, as plain text.
assistant_text() {
  [ -f "${EVENTS:-}" ] || return 0
  python3 - "$EVENTS" <<'PY'
import json, sys
for line in open(sys.argv[1]):
    try:
        e = json.loads(line)
    except ValueError:
        continue
    if e.get("type") == "assistant.message":
        print(e["data"].get("content") or "")
PY
}

# Whether skill $1 ran: invoked as a skill, or its SKILL.md read with a tool.
skill_applied() {
  [ "$(invoked_count "$1")" -ge 1 ] && return 0
  [ -f "${EVENTS:-}" ] || return 1
  grep '"type":"tool.execution_start"' "$EVENTS" | grep -q "skills/$1/SKILL.md"
}

pass() { echo "pass: $*"; exit 0; }
fail() { echo "FAIL: $*"; exit 1; }
