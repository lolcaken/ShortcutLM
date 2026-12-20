#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=.
if [[ ${1:-} == train ]]; then
  python -m v4.train
  python -m v4.calibrate
  python -m v4.refine
  for dir in models/*V4; do
    gzip -9n -c "$dir/rows.bin" | split -d -b 2200000 - "$dir/rows.gz."
  done
fi
python -m v4.build
python -m v4.evaluate
python -m v4.test_menu
