#!/usr/bin/env bash
set -euo pipefail
export SLM_TEACHERS="${SLM_TEACHERS:-.cache/56/teachers}"
python -m p4.teachers fetch
python -m p4.teachers check
python -m p4.transfer 0 1 2
python -m p4.train pilot
bash p4/final.sh
python -m p4.teachers free
python -m p4.freeze
