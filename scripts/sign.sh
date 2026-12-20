#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
mkdir -p shortcuts/release
for path in shortcuts/generated/*.shortcut; do
  shortcuts sign -m anyone -i "$path" -o "shortcuts/release/$(basename "$path")"
done
