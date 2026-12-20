#!/usr/bin/env bash
set -euo pipefail
export PYTHONPATH=.
if [[ ${1:-} == train ]]; then
  python -m v5.prepare
  g++ -std=c++17 -O3 -ffast-math -march=native v5/foundation.cpp -o .cache/v5/train
  (cd .cache/v5 && ./train 100000000 foundation | tee -a log)
  python -m v5.train --extended
  gzip -9n -c models/NanoV5/rows.bin | split -d -b 1600000 - models/NanoV5/rows.gz.
fi
python -m v4.build NanoV5
python -m v5.audit
