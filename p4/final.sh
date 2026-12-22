#!/usr/bin/env bash
set -eu
python -m p4.train Nano 12 2 5000
python -m p4.train Micro 20 2 6000
python -m p4.train Experimental 28 2 7500
python -m p4.train tunedNano 12 2 3250
python -m p4.train tunedMicro 20 2 3500
python -m p4.train tunedExperimental 28 2 4000
