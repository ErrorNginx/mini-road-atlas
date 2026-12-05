#!/usr/bin/env bash
# gitleaks via Docker (no host Python needed).
# Modes: staged (pre-commit hook) | all (every commit in history).
set -euo pipefail
GITLEAKS_IMAGE="zricethezav/gitleaks:v8.30.1@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f"
root=$(git rev-parse --show-toplevel)
mode=${1:-staged}
run() { docker run --rm -v "$root:/repo" -w /repo -e GIT_CONFIG_COUNT=1 \
          -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0='*' \
          "$GITLEAKS_IMAGE" "$@"; }
case "$mode" in
  staged) run git --pre-commit --staged --redact --no-banner /repo ;;
  # Only what git tracks: a plain directory scan would flag the local,
  # git-ignored .env (which holds the real password by design).
  all)    run git --redact --no-banner /repo ;;
  *) echo "usage: $0 staged|all" >&2; exit 2 ;;
esac
