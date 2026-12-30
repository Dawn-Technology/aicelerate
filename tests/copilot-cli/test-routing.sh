#!/usr/bin/env bash
# Copilot routing evals: do aimate skills fire when they should, on Copilot?
#
# Copilot is the primary host for Dawn's developers, so firing is measured here,
# not assumed from Claude Code results. The prompts are shared with the Claude
# Code plugin-eval cases (plugins/aimate/evals/plugin/*/prompt.md) so both hosts
# are measured on identical phrasings. Each run pins --session-id and the fire
# verdict comes from the structured "skill.invoked" events in that session's
# ~/.copilot/session-state/<id>/events.jsonl — not from reply text. The skill
# sits in the event's data.name (Copilot CLI 1.0.98 and 1.0.120); data.skillName
# and an "aimate:" prefix are accepted too, so a rename doesn't read as 0 fires.
#
# Spends Copilot quota; run on demand. RUNS=N repeats each prompt (default 1).
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
CASES_DIR="$REPO_ROOT/plugins/aimate/evals/plugin"
RUNS="${RUNS:-1}"

if ! command -v copilot >/dev/null 2>&1; then
  echo "SKIP: 'copilot' CLI not found on PATH." >&2
  exit 3
fi

# case-directory ; skill name pattern (ERE, | allowed) ; fire or quiet
CASES=(
  "decompose-routes-to-a-skill;split-spec|write-plan|prepare-ticket|write-prd;fire"
  "commit-message-fires;write-commit-message;fire"
  "commit-message-stays-quiet-on-review;write-commit-message;quiet"
  "prepare-ticket-fires;prepare-ticket|validate-ticket;fire"
  "implement-stays-quiet-on-readiness;implement-ticket;quiet"
  "plan-fires-on-break-down-ticket;write-plan;fire"
  "ship-ticket-fires;ship-ticket;fire"
  "ship-stays-quiet-on-implement;ship-ticket;quiet"
)

strip_frontmatter() { awk 'c==2 {print} /^---$/ {c++}' "$1"; }

# Prints the skill names from the session's skill.invoked events, one per line,
# without an "aimate:" prefix. Prints nothing when the events file is missing.
invoked_skills() {
  [ -f "$1" ] || return 0
  grep '"type":"skill.invoked"' "$1" \
    | grep -oE '"(skillName|name)":"[^"]*"' \
    | sed -E 's/^"[A-Za-z]+":"(aimate:)?//; s/"$//' || true
}

new_uuid() { python3 -c "import uuid; print(uuid.uuid4())"; }

PASS=0; FAIL=0
for entry in "${CASES[@]}"; do
  IFS=';' read -r dir pattern mode <<<"${entry}"
  prompt="$(strip_frontmatter "$CASES_DIR/$dir/prompt.md")"
  fires=0
  seen=""
  for ((i = 1; i <= RUNS; i++)); do
    sid="$(new_uuid)"
    work="$(mktemp -d)"
    (cd "$work" && git init -q && echo "# project" > README.md && git add -A && git -c user.email=t@t -c user.name=t commit -qm init)
    timeout 300 copilot -p "$prompt" --session-id "$sid" --allow-all-tools -s -C "$work" >/dev/null 2>&1 || true
    run_skills="$(invoked_skills "$HOME/.copilot/session-state/$sid/events.jsonl")"
    if printf '%s\n' "$run_skills" | grep -Eqx "$pattern"; then
      fires=$((fires + 1))
    fi
    seen+="${run_skills:+$run_skills }"
  done
  seen="$(printf '%s' "$seen" | tr ' ' '\n' | sed '/^$/d' | sort | uniq -c | awk '{printf "%s%s×%s", (NR > 1 ? ", " : ""), $2, $1}')"
  seen="invoked: ${seen:-none}"
  if [ "$mode" = "fire" ]; then
    if [ "$fires" -gt 0 ]; then echo "  PASS: $dir fired ($fires/$RUNS; $seen)"; PASS=$((PASS + 1)); else echo "  FAIL: $dir never fired in $RUNS run(s) ($seen)"; FAIL=$((FAIL + 1)); fi
  else
    if [ "$fires" -eq 0 ]; then echo "  PASS: $dir stayed quiet ($seen)"; PASS=$((PASS + 1)); else echo "  FAIL: $dir fired $fires/$RUNS time(s), must stay quiet ($seen)"; FAIL=$((FAIL + 1)); fi
  fi
done

echo
echo "Passed: $PASS, failed: $FAIL (fire verdicts from session events, not reply text)"
[ "$FAIL" -eq 0 ]
