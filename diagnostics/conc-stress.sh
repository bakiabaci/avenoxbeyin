#!/bin/bash
# Diagnose the ubuntu-latest failure of tests/hooks_test.sh test 12:
# "100 eşzamanlı çağrı sonrası sayaç 100 değil".
# Mirrors the upstream test's exact 100-parallel-call pattern against the real
# hooks, then reports which silent fail-open path (if any) loses increments.
set -u

HERE=$(CDPATH= cd "$(dirname "$0")/.." && pwd)
REPRO="$HERE/diagnostics-vault"
rm -rf "$REPRO"
mkdir -p "$REPRO/vault/.claude"
cp -r "$HERE/template/.claude/hooks" "$REPRO/vault/.claude/"
cp "$HERE/template/.claude/settings.json" "$REPRO/vault/.claude/" 2>/dev/null || true

python3 "$HERE/diagnostics/instrument_counter.py" "$REPRO/vault/.claude/hooks/prompt-counter.sh"

VAULT="$REPRO/vault"
STATE="$VAULT/.claude/scripts/.state"
KEY=$(python3 -c 'import hashlib; print(hashlib.sha256(b"s-counter-concurrent").hexdigest())')
COUNT_FILE="$STATE/prompt_count.$KEY"
LOG="$STATE/exit-paths.log"

printf '%s\n' '{"session_id":"s-counter-concurrent","transcript_path":"/tmp/transcript.jsonl"}' \
  | CLAUDE_PROJECT_DIR="$VAULT" "$VAULT/.claude/hooks/session-start.sh" >/dev/null

echo "nproc: $(nproc)"
echo "vanilla count after session-start: $(sed -n '1p' "$COUNT_FILE" 2>/dev/null)"

ROUNDS=20
BAD=0
r=1
while [ "$r" -le "$ROUNDS" ]; do
  printf '%s\n' 0 > "$COUNT_FILE"
  : > "$LOG"
  start=$(date +%s)
  pids=""
  i=1
  while [ "$i" -le 100 ]; do
    printf '%s\n' '{"session_id":"s-counter-concurrent","prompt":"eşzamanlı"}' \
      | CLAUDE_PROJECT_DIR="$VAULT" "$VAULT/.claude/hooks/prompt-counter.sh" >/dev/null &
    pids="$pids $!"
    i=$((i + 1))
  done
  for p in $pids; do wait "$p" || true; done
  elapsed=$(( $(date +%s) - start ))
  count=$(sed -n '1p' "$COUNT_FILE" 2>/dev/null)
  tally=$(sort "$LOG" 2>/dev/null | uniq -c | tr '\n' ';')
  [ -n "$tally" ] || tally="(none)"
  leftover=no
  [ -d "$COUNT_FILE.lock" ] && leftover=yes
  echo "round $r: count=$count elapsed=${elapsed}s leftover-lock=$leftover lost-paths: $tally"
  [ "$count" = 100 ] || BAD=$((BAD + 1))
  r=$((r + 1))
done

echo "rounds-with-lost-increments: $BAD / $ROUNDS"
if [ "$BAD" -gt 0 ]; then
  echo "REPRODUCED"
  exit 1
fi
echo "NOT REPRODUCED on this runner"
