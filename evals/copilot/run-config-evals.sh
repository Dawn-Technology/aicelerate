#!/usr/bin/env bash
# Copilot behavioral evals for the Aimate configuration (.aimate.json).
#
# Each case in cases/<id>/ has:
#   prompt.md   the prompt (frontmatter: description, timeout in seconds)
#   workdir/    files copied into a fresh git repo and committed as the
#               baseline: the .aimate.json under test and any stub project
#               skills in .github/skills/
#   setup.sh    optional; runs in the workdir after the baseline commit
#               (stage a change, add a bare remote)
#   check.sh    runs in the workdir after the agent; exit 0 is a pass. It
#               gets EVENTS (the session's events.jsonl), BASELINE (the
#               baseline sha) and the helpers in lib.sh.
#
# The plugin loads from this checkout through --plugin-dir, so the run
# measures the working tree, not an installed aimate. Set AIMATE_PLUGIN_DIR=
# (empty) to use the installed plugin instead.
#
# Spends Copilot credits; run on demand, never in CI.
#   evals/copilot/run-config-evals.sh [case-id ...]   (default: all cases)
#   RUNS=N  runs per case (default 1)   MODEL=M  pin the model
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$HERE/../.." && pwd)"
RUNS="${RUNS:-1}"
PLUGIN_DIR="${AIMATE_PLUGIN_DIR-$REPO_ROOT/plugins/aimate}"

if ! command -v copilot >/dev/null 2>&1; then
  echo "SKIP: 'copilot' CLI not found on PATH." >&2
  exit 3
fi

if [ "$#" -gt 0 ]; then cases=("$@"); else cases=($(ls "$HERE/cases")); fi

frontmatter() { awk -v k="$2" 'c==1 && $0 ~ "^"k":" {sub("^"k":[ ]*",""); print} /^---$/ {c++}' "$1"; }
strip_frontmatter() { awk 'c==2 {print} /^---$/ {c++}' "$1"; }

stamp="$(date +%Y-%m-%dT%H-%M-%S)"
out="$REPO_ROOT/evals/results/copilot-$stamp"
mkdir -p "$out"
args=(--allow-all --no-ask-user -s)
[ -n "$PLUGIN_DIR" ] && args+=(--plugin-dir "$PLUGIN_DIR")
[ -n "${MODEL:-}" ] && args+=(--model "$MODEL")
echo "copilot $(copilot --version 2>/dev/null | head -1), aimate from ${PLUGIN_DIR:-installed plugin}, $RUNS run(s) per case"
echo "results: $out"

PASS=0; FAIL=0
for id in "${cases[@]}"; do
  dir="$HERE/cases/$id"
  [ -f "$dir/prompt.md" ] || { echo "  unknown case: $id" >&2; exit 2; }
  prompt="$(strip_frontmatter "$dir/prompt.md")"
  limit="$(frontmatter "$dir/prompt.md" timeout)"
  passes=0
  for ((i = 1; i <= RUNS; i++)); do
    sid="$(python3 -c 'import uuid; print(uuid.uuid4())')"
    work="$(mktemp -d)/repo"
    mkdir -p "$work"
    [ -d "$dir/workdir" ] && cp -R "$dir/workdir/." "$work/"
    (cd "$work" && git init -q -b main && git add -A && git -c user.email=t@t -c user.name=t commit -qm baseline)
    baseline="$(git -C "$work" rev-parse HEAD)"
    [ -f "$dir/setup.sh" ] && (cd "$work" && bash "$dir/setup.sh")
    t0=$(date +%s)
    (cd "$work" && timeout "${limit:-600}" copilot -p "$prompt" --session-id "$sid" "${args[@]}") \
      >"$out/$id-$i.reply.txt" 2>&1 || true
    secs=$(( $(date +%s) - t0 ))
    events="$HOME/.copilot/session-state/$sid/events.jsonl"
    [ -f "$events" ] && cp "$events" "$out/$id-$i.events.jsonl"
    verdict="$(cd "$work" && EVENTS="$events" BASELINE="$baseline" LIB="$HERE/lib.sh" bash -c "source \"\$LIB\"; source \"$dir/check.sh\"" 2>&1)" \
      && ok=1 || ok=0
    printf '%s\n' "$verdict" >"$out/$id-$i.verdict.txt"
    skills="$(EVENTS="$events" bash -c "source '$HERE/lib.sh'; invoked_skills | sort | uniq -c | awk '{printf \"%s%s×%s\", (NR>1?\", \":\"\"), \$2, \$1}'")"
    if [ "$ok" -eq 1 ]; then passes=$((passes + 1)); fi
    echo "    run $i: $([ "$ok" -eq 1 ] && echo pass || echo FAIL) in ${secs}s (skills: ${skills:-none}) — $(tail -1 <<<"$verdict")"
    echo "$work" >"$out/$id-$i.workdir.txt"
  done
  if [ "$passes" -eq "$RUNS" ]; then echo "  PASS: $id ($passes/$RUNS)"; PASS=$((PASS + 1)); else echo "  FAIL: $id ($passes/$RUNS)"; FAIL=$((FAIL + 1)); fi
done

echo
echo "Passed: $PASS, failed: $FAIL (verdicts from session events and git state; details in $out)"
[ "$FAIL" -eq 0 ]
