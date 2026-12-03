#!/usr/bin/env bash
# Ramp daily apply cap: day1=40 → stable 70–80 after error rate looks low.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
source .venv/bin/activate 2>/dev/null || true

CAP="${1:-40}"
export DAILY_APPLY_CAP="$CAP"
export DAILY_EMAIL_CAP="${DAILY_EMAIL_CAP:-8}"
export DRY_RUN="${DRY_RUN:-0}"

echo "Running JobHunt with DAILY_APPLY_CAP=$CAP DRY_RUN=$DRY_RUN"
python -m jobhunt

echo
echo "Ramp guide:"
echo "  1) DRY_RUN=1 ./scripts/ramp_volume.sh 40     # inspect matches"
echo "  2) python -m jobhunt --bootstrap-seen       # once"
echo "  3) DRY_RUN=0 ./scripts/ramp_volume.sh 40     # first live week"
echo "  4) ./scripts/ramp_volume.sh 70               # when failures are low"
echo "  5) ./scripts/ramp_volume.sh 80               # full volume"
