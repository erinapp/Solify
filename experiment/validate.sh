#!/bin/bash
# Re-run the 8 questions through the SAME Opus model, with SOL-STYLE.md prepended.
# If the directive works, word counts should land near Sol's.

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
EXP=$ROOT/experiment
mkdir -p "$EXP/raw_styled"
cd "$ROOT" || exit 1

run_one() {
  local qfile=$1
  local qname
  qname=$(basename "$qfile" .txt)
  local start end
  start=$(date +%s)
  cursor-agent --model claude-opus-5-high --mode ask --trust -p --output-format text \
    "$(cat "$ROOT/SOL-STYLE.md")

The above is your standing response style. Follow it.

---

$(cat "$qfile")" > "$EXP/raw_styled/${qname}.txt" 2>/dev/null
  end=$(date +%s)
  echo "$((end - start))" > "$EXP/raw_styled/${qname}.txt.secs"
  echo "done $qname $((end - start))s"
}
export -f run_one
export EXP ROOT

ls "$EXP"/questions/q*.txt | xargs -P 4 -L 1 bash -c 'run_one "$0"'
echo "VALIDATION COMPLETE"
