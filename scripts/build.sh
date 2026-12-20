#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONPATH=.
if [[ ${1:-} == train ]]; then python training/train.py; fi
python compiler/generate.py
python training/evaluate.py > benchmarks/probes.txt
python training/quantize.py > benchmarks/quant.txt
python tests/holdout.py > benchmarks/holdout.txt
python tests/check.py | tee benchmarks/check.txt
