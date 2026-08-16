#!/usr/bin/env bash
set -euo pipefail

TARGET="${1:-test}"

if [[ "$TARGET" != "test" && "$TARGET" != "production" ]]; then
  echo "Usage: $0 [test|production]"
  exit 1
fi

if [[ -n "$(git status --porcelain)" ]]; then
  echo "ERROR: uncommitted changes. Commit or stash first."
  exit 1
fi

echo "==> Building API (syntax check)..."
python -m py_compile src/api/main.py
python -m py_compile src/pipeline/daily_runner.py
echo "    Build OK"

echo "==> Running tests..."
python -m pytest tests/ -q || { echo "Tests failed — aborting deploy."; exit 1; }

BRANCH="$TARGET"
COMMIT="$(git rev-parse --short HEAD)"

echo "==> Pushing $(git rev-parse --short HEAD) to $BRANCH..."
git push --force-with-lease origin "HEAD:refs/heads/$BRANCH"

echo "==> Deployed $COMMIT to $BRANCH"
echo "    Watch: https://github.com/Emt-tz/AlphaSignal-DSE/actions"
