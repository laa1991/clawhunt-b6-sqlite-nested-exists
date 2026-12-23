#!/bin/bash
# Harbor verifier entrypoint: rebuild the patched SQLite from source and run
# the hidden nested-EXISTS test suite.  Reward 1 = all groups match, else 0.
set -uo pipefail

mkdir -p /logs/verifier

cd /workspace || { echo 0 > /logs/verifier/reward.txt; exit 0; }

rm -f sqlite3
if ! make > /tmp/verifier-build.log 2>&1; then
  echo "BUILD FAILED"
  tail -40 /tmp/verifier-build.log
  echo 0 > /logs/verifier/reward.txt
  exit 0
fi

if python3 /tests/check.py; then
  echo 1 > /logs/verifier/reward.txt
else
  echo 0 > /logs/verifier/reward.txt
fi
exit 0
