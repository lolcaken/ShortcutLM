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
python -m p4.resources
python -m p4.acquire
python -m p4.public
python -m p4.memory
python -m p4.conversation Nano Micro Experimental
python -m p4.bridge Nano Micro Experimental
python -m p4.replay
python -m p4.runtime
python -m p4.compare
