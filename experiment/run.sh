#!/bin/bash
# Runs every question against every model via cursor-agent.
# Same harness, same flags, same cwd -> the only variable is the model.

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
EXP=$ROOT/experiment
cd "$ROOT" || exit 1

run_one() {
  local key=$1 model=$2 qfile=$3
  local qname
  qname=$(basename "$qfile" .txt)
  local out="$EXP/raw/${qname}__${key}.txt"
  local start end
  start=$(date +%s)
  cursor-agent --model "$model" --mode ask --trust -p --output-format text \
    "$(cat "$qfile")" > "$out" 2>"$out.err"
  end=$(date +%s)
  echo "$((end - start))" > "$out.secs"
  echo "done ${qname} ${key} $((end - start))s"
}
export -f run_one
export EXP ROOT

JOBS=$EXP/jobs.txt
: > "$JOBS"
for q in "$EXP"/questions/q*.txt; do
  echo "sol|gpt-5.6-sol-high|$q" >> "$JOBS"
  echo "opus|claude-opus-5-high|$q" >> "$JOBS"
done

# 4 at a time to stay clear of rate limits
tr '|' ' ' < "$JOBS" | xargs -P 4 -L 1 bash -c 'run_one "$0" "$1" "$2"'

echo "ALL RUNS COMPLETE"
