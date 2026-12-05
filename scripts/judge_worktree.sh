#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 2 ]; then
  echo '{"valid":false,"score":0.0,"error":"usage: judge_worktree.sh <worktree> <sha256_file>"}'
  exit 1
fi

MAIN_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
WT="$(cd "$1" && pwd)"
LOCK_FILE="$2"
VENV_BIN="$MAIN_ROOT/.venv/bin"

if ! (cd "$WT" && sha256sum -c "$LOCK_FILE" >/dev/null 2>&1); then
  echo '{"valid":false,"score":0.0,"error":"anti-goodhart sha256 fixture lock mismatch"}'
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

PYTHONPATH="$WT/src" "$VENV_BIN/python" "$WT/scripts/judge_walkforward.py" --repo "$WT"
