#!/usr/bin/env bash
# Same build as Vercel (vercel.json buildCommand): site/ and results/ become public/.
set -euo pipefail
cd "$(dirname "$0")/.."
rm -rf public
mkdir -p public && cp -r site/. public/ && cp -r results public/results
echo "public/ ready: $(ls public | wc -l) entries"
