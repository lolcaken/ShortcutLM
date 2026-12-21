#!/usr/bin/env bash
set -euo pipefail
python -m v56.fetch
python -m v56.prepare
python -m v56.teacher 0 1 2
python -m v56.distill
python -m v56.forge prepare
python -m v56.forge pilot
python -m v56.forge Nano distill
python -m v56.forge Micro
python -m v56.forge Experimental
