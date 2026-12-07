#!/usr/bin/env bash
# Scaffold a standalone Go smoke-test harness into <target-dir>/smoke/.
# Usage: bash smoke-client/scripts/scaffold.sh [--recipe in-process|http] [--force] <target-dir>
set -euo pipefail

RECIPE="in-process"
FORCE=0
TARGET=""

while [[ $# -gt 0 ]]; do
    case "$1" in
        --recipe) RECIPE="$2"; shift 2 ;;
        --force) FORCE=1; shift ;;
        -h|--help)
            echo "Usage: scaffold.sh [--recipe in-process|http] [--force] <target-dir>"
            exit 0 ;;
        *) TARGET="$1"; shift ;;
    esac
done

[[ -n "$TARGET" ]] || { echo "scaffold: missing <target-dir>" >&2; exit 2; }
[[ "$RECIPE" == "in-process" || "$RECIPE" == "http" ]] || { echo "scaffold: invalid --recipe $RECIPE" >&2; exit 2; }

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ASSETS="$SCRIPT_DIR/../assets"
DEST="$TARGET/smoke"

if [[ -e "$DEST" && $FORCE -eq 0 ]]; then
    echo "scaffold: $DEST already exists (pass --force to overwrite)" >&2
    exit 1
fi

mkdir -p "$DEST/testdata"
cp "$ASSETS/smoke/main.go" "$DEST/main.go"
cp "$ASSETS/smoke/parser.go" "$DEST/parser.go"
cp "$ASSETS/smoke/runner.go" "$DEST/runner.go"
cp "$ASSETS/smoke/build.sh" "$DEST/build.sh"
cp "$ASSETS/smoke/.gitignore" "$DEST/.gitignore"
chmod +x "$DEST/build.sh"

if [[ "$RECIPE" == "http" ]]; then
    cp "$ASSETS/http/adapter.go" "$DEST/adapter.go"
    cp "$ASSETS/http/sample_input.jsonl" "$DEST/testdata/sample_input.jsonl"
else
    cp "$ASSETS/smoke/adapter.go" "$DEST/adapter.go"
    cp "$ASSETS/smoke/testdata/sample_input.jsonl" "$DEST/testdata/sample_input.jsonl"
fi

echo "scaffolded ($RECIPE): $DEST"
