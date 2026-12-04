#!/usr/bin/env python3
"""Instrument prompt-counter.sh's silent fail-open paths for the concurrency diagnose run.

Adds an append-only marker to $BEYIN_STATE_DIR/exit-paths.log right before each
silent `exit 0` (or lost write) that can skip a counter increment:
  libfail | nokey | locktimeout | mvfail
"""
import pathlib
import sys


def main() -> int:
    target = pathlib.Path(sys.argv[1])
    s = target.read_text(encoding="utf-8")

    marker = (
        'BEYIN_DIAG_LOG="$BEYIN_STATE_DIR/exit-paths.log"\n'
        'beyin_diag() { echo "$1 $PPID" >> "$BEYIN_DIAG_LOG" 2>/dev/null || :; }\n'
    )
    anchor = 'BEYIN_SESSION_KEY=$(beyin_session_key 2>/dev/null || :)\n'
    assert anchor in s, "session key anchor missing"
    s = s.replace(anchor, marker + anchor, 1)

    replacements = [
        ('[ -n "$BEYIN_SESSION_KEY" ] || exit 0',
         '[ -n "$BEYIN_SESSION_KEY" ] || { beyin_diag nokey; exit 0; }'),
        ('[ "$BEYIN_LOCK_ATTEMPT" -lt 500 ] || exit 0',
         '[ "$BEYIN_LOCK_ATTEMPT" -lt 500 ] || { beyin_diag locktimeout; exit 0; }'),
        ('mv -f "$BEYIN_COUNT_TMP" "$BEYIN_PROMPT_COUNT_FILE" 2>/dev/null || :',
         'mv -f "$BEYIN_COUNT_TMP" "$BEYIN_PROMPT_COUNT_FILE" 2>/dev/null || { beyin_diag mvfail; :; }'),
        ('if printf \'%s\\n\' "$BEYIN_COUNT" > "$BEYIN_COUNT_TMP" 2>/dev/null; then',
         'if printf \'%s\\n\' "$BEYIN_COUNT" > "$BEYIN_COUNT_TMP" 2>/dev/null; then\n  :'),
    ]
    for old, new in replacements:
        if old not in s:
            print(f"WARN: pattern not found: {old[:50]}")
            continue
        s = s.replace(old, new, 1)

    target.write_text(s, encoding="utf-8")
    print("instrumented:", target)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
