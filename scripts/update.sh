#!/usr/bin/env bash
# One-command update once this project is a git clone: no zip downloads.
set -e
cd "$(dirname "$0")/.."
git pull --ff-only
source .venv/bin/activate
pip install -e '.[ui]'
echo "Updated. Restart with: bash scripts/run_local.sh"
