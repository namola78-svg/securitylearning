#!/usr/bin/env bash
# Retry infrastructure installation only. Product tests must never use this helper.
set -euo pipefail
budget=$1
attempts=$2
log=$3
shift 3
[[ "$budget" =~ ^[1-9][0-9]*$ && "$attempts" =~ ^[1-9][0-9]*$ ]]
mkdir -p "$(dirname "$log")"
for ((attempt=1; attempt<=attempts; attempt++)); do
  printf 'installation attempt %s/%s; timeout=%ss; UTC=%s\n' "$attempt" "$attempts" "$budget" "$(date -u +%FT%TZ)" | tee -a "$log"
  set +e
  timeout --signal=TERM --kill-after=10s "${budget}s" "$@" 2>&1 | tee -a "$log"
  statuses=("${PIPESTATUS[@]}")
  set -e
  status=${statuses[0]}
  # A failed evidence write must not become a successful installation.
  if (( statuses[1] != 0 )); then exit "${statuses[1]}"; fi
  printf '%s\t%s\t%s\n' "$attempt" "$status" "$(date -u +%FT%TZ)" >> "$log.attempts.tsv"
  if (( status == 0 )); then exit 0; fi
  if (( attempt < attempts )); then sleep 5; fi
done
exit "$status"
