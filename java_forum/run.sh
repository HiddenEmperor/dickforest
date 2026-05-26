#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

mkdir -p out data
find src -name '*.java' | sort > .sources
javac -encoding UTF-8 -d out @.sources

PORT="${PORT:-8088}" \
ACCESS_KEY="${ACCESS_KEY:-localpass123}" \
java -cp out dickforest.DickForestServer
