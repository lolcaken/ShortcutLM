#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=.
if [[ ${1:-} == train ]]; then python v2/train.py nano2 micro2 experimental2; fi
python v2/evaluate.py
python v2/transfer.py | tee benchmarks/transfer.txt
python v2/native.py
gzip -9n -c shortcuts/generated/experimental2.shortcut > shortcuts/generated/experimental2.shortcut.gz
