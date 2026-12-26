#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 2 ]; then
  echo '{"valid":false,"score":0.0,"error":"usage: judge_worktree.sh <worktree> <sha256_file> [combined|curr|arch]"}'
  exit 1
fi

MAIN_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WT="$(cd "$1" && pwd)"
LOCK_FILE="$(cd "$(dirname "$2")" && pwd)/$(basename "$2")"
SPLIT="${3:-combined}"
VENV_BIN="$MAIN_ROOT/.venv/bin"

if ! (cd "$WT" && sha256sum -c "$LOCK_FILE" >/dev/null 2>&1); then
  echo '{"valid":false,"score":0.0,"error":"anti-goodhart sha256 lock mismatch (tests/scripts/fixtures modified)"}'
  exit 0
fi

if ! (cd "$WT" && PYTHONPATH="$WT/src" "$VENV_BIN/python" -m unittest discover -s tests -q >/tmp/judge_test.log 2>&1); then
  git -C "$WT" checkout -- gw3/fpl_master_database_FINAL_v5.csv gw3/scenario_forge.md >/dev/null 2>&1 || true
  err_tail="$(tail -n 10 /tmp/judge_test.log | tr '\n' ' ' | sed 's/"/\\"/g')"
  echo "{\"valid\":false,\"score\":0.0,\"error\":\"unittest failed: $err_tail\"}"
  exit 0
fi
git -C "$WT" checkout -- gw3/fpl_master_database_FINAL_v5.csv gw3/scenario_forge.md >/dev/null 2>&1 || true

if ! (cd "$WT" && "$VENV_BIN/ruff" check src tests >/tmp/judge_ruff.log 2>&1); then
  err_tail="$(head -n 8 /tmp/judge_ruff.log | tr '\n' ' ' | sed 's/"/\\"/g')"
  echo "{\"valid\":false,\"score\":0.0,\"error\":\"ruff failed: $err_tail\"}"
  exit 0
fi

if ! (cd "$WT" && "$VENV_BIN/ty" check >/tmp/judge_ty.log 2>&1); then
  err_tail="$(head -n 8 /tmp/judge_ty.log | tr '\n' ' ' | sed 's/"/\\"/g')"
  echo "{\"valid\":false,\"score\":0.0,\"error\":\"ty failed: $err_tail\"}"
  exit 0
fi

# Always invoke the trusted judge script from MAIN_ROOT, never the worker worktree.
PYTHONPATH="$WT/src" "$VENV_BIN/python" "$MAIN_ROOT/scripts/judge_walkforward.py" --repo "$WT" --split "$SPLIT"
