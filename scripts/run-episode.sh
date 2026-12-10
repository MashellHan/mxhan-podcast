#!/usr/bin/env bash
set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PROFILE="${1:-$REPO_ROOT/config/profiles/ai-daily.json}"
DATE="${2:-$(date +%Y-%m-%d)}"
EP_DIR="$REPO_ROOT/content/episodes/$DATE"
SITE_OUT="${3:-$REPO_ROOT/output/site}"
WORK_DIR="${4:-$REPO_ROOT/output/work}"

"$REPO_ROOT/.venv/bin/python" -m podcast_studio.cli ingest \
  --profile "$PROFILE" \
  --date "$DATE" \
  --out "$EP_DIR"

if [[ ! -f "$EP_DIR/script.json" ]]; then
  echo "Brief generated at $EP_DIR/brief.json"
  echo "Next: write or update $EP_DIR/script.json, then rerun this script to synthesize audio and build site."
  exit 0
fi

"$REPO_ROOT/.venv/bin/python" -m podcast_studio.cli build \
  --profile "$PROFILE" \
  --script "$EP_DIR/script.json" \
  --brief "$EP_DIR/brief.json" \
  --site-out "$SITE_OUT" \
  --work-dir "$WORK_DIR"
