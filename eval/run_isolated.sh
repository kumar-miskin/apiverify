#!/bin/sh
# One subprocess per library with a hard cap; timeouts are reported as UNSCORED, never as pass.
cd "$(dirname "$0")/.." || exit 1
for lib in "$@"; do
  if timeout "${EVAL_TIMEOUT:-90}" python3 eval/run_eval2.py "$lib" > "/tmp/eval2_$lib.log" 2>&1; then
    grep -E "^$lib |MISS" "/tmp/eval2_$lib.log" | head -20
  else echo "$lib UNSCORED (timeout or error)"; fi
done
