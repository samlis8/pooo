#!/usr/bin/env bash
set -euo pipefail

output=${1:?Provide an output directory}
mkdir -p "$output"
git archive --format=zip --prefix=pooo/ --output="$output/pooo.zip" HEAD -- \
  README.md README.en.md install.py skills tools contracts examples
(cd "$output" && shasum -a 256 pooo.zip > pooo.zip.sha256)
