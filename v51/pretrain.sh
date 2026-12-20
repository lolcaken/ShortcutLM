#!/usr/bin/env bash
set -euo pipefail
python -m v5.prepare
if [ ! -s .cache/51/Experimental/vocab.json ]; then python -m v51.prepare;fi
train_one(){
 local name=$1 width=$2 budget=$3
 local dir=.cache/51/$name
 g++ -O3 -ffast-math -std=c++17 -march=native -DWIDTH="$width" v51/foundation.cpp -o "$dir/train"
 (cd "$dir"; ./train "$budget" "$4" | tee -a "$4.log")
}
train_one Micro 64 "$1" "$2" &
pid=$!
train_one Experimental 96 "$1" "$2"
wait "$pid"
