#!/usr/bin/env bash
# Build the smoke-test binary: smoke/bin/smoke
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

cd "${REPO_ROOT}"
mkdir -p smoke/bin

echo "-> building smoke/bin/smoke"
go build -o smoke/bin/smoke ./smoke

echo
echo "built: ${REPO_ROOT}/smoke/bin/smoke"
echo "usage:"
echo "  ./smoke/bin/smoke -input=smoke/testdata/sample_input.jsonl -dry-run"
echo "  ./smoke/bin/smoke -input=smoke/testdata/sample_input.jsonl [-config=<path>]"
