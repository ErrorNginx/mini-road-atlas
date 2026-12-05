#!/usr/bin/env bash
# Usage: scripts/timed.sh <logfile> <stage> <command...>
# Runs the command, appends "stage status seconds" to the log, keeps the exit code.
set -uo pipefail
log=$1 stage=$2; shift 2
mkdir -p "$(dirname "$log")"
start=$(date +%s.%N)
"$@"; rc=$?
secs=$(awk -v s="$start" -v e="$(date +%s.%N)" 'BEGIN{printf "%.1f", e-s}')
status=$([ $rc -eq 0 ] && echo ok || echo "FAILED($rc)")
printf '%s\tstage=%s\tstatus=%s\tseconds=%s\n' "$(date -Iseconds)" "$stage" "$status" "$secs" | tee -a "$log"
exit $rc
