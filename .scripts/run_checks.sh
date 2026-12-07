#!/usr/bin/env bash
# Single executable CI entrypoint for tacit.
# Usage: bash .scripts/run_checks.sh [--strict-docs]
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

STRICT_FLAG=()
if [[ "${1:-}" == "--strict-docs" ]]; then
    STRICT_FLAG=(--strict-docs)
fi

echo "==> lint_repo.py"
python3 .scripts/lint_repo.py "${STRICT_FLAG[@]}"

echo "==> bailiff common selftest"
node bailiff/scripts/common/selftest.js

echo "==> bailiff go selftest"
node bailiff/scripts/go/selftest.js

echo "==> installer tests"
bash .scripts/test-install.sh

echo "==> fleet-x tests"
(cd bot_fleet/fleet-x && python3 -m unittest discover -s tests -v)

echo "==> repo unit tests (plumb, herald, ledger, inquest, artifacts, json-to-schema)"
python3 -m unittest discover -s .scripts/tests -v

echo "==> smoke-client Go tests & static clean check"
(cd smoke-client/assets/smoke && go test -v ./...)
node bailiff/scripts/go/check_errors.js smoke-client/assets/smoke/main.go smoke-client/assets/smoke/parser.go smoke-client/assets/smoke/runner.go smoke-client/assets/smoke/adapter.go smoke-client/assets/http/adapter.go
node bailiff/scripts/go/check_defer.js smoke-client/assets/smoke/main.go smoke-client/assets/smoke/parser.go smoke-client/assets/smoke/runner.go smoke-client/assets/smoke/adapter.go smoke-client/assets/http/adapter.go
node bailiff/scripts/go/check_context.js smoke-client/assets/smoke/main.go smoke-client/assets/smoke/parser.go smoke-client/assets/smoke/runner.go smoke-client/assets/smoke/adapter.go smoke-client/assets/http/adapter.go
node bailiff/scripts/go/check_logging.js smoke-client/assets/smoke/main.go smoke-client/assets/smoke/parser.go smoke-client/assets/smoke/runner.go smoke-client/assets/smoke/adapter.go smoke-client/assets/http/adapter.go

echo "ALL CHECKS PASSED"
