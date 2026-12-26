#!/usr/bin/env bash
# Run every check even when an earlier check reports findings.
set -u
dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)" || exit 2
status=0
run_check() {
    local rc=0
    node "$@" || rc=$?
    if (( rc > status )); then status=$rc; fi
}
for check in local_paths secrets prethink; do
    run_check "$dir/common/check_$check.js"
done
if (( $# )); then
    for check in logging errors context defer; do
        run_check "$dir/go/check_$check.js" "$@"
    done
fi
exit "$status"
