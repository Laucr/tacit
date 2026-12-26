# Go drift detectors

Use script paths relative to the installed Scout directory. Run from the project root with verified commit hashes. Pass individual filenames as separate arguments. Skip file-based checks when their input list is empty.

| Script under `scripts/go/` | Arguments |
|---|---|
| `detect_structural.js` | `<old> <head>` |
| `detect_dependencies.js` | `<old> <head>` for root `go.mod` changes |
| `detect_interfaces.js` | `<old> <head> <changed.go...>` including removed paths |
| `detect_conventions.js` | `<rules.mdc> <existing-changed.go...>` using files matching the reviewed revision |

Run each with Node. Collect newline-delimited JSON from every detector. Exit 1 with findings is expected. Treat diagnostics or malformed output as incomplete coverage. Verify findings against the diff, especially for mixed-language projects or local edits.

Feed the combined JSON lines to `node scripts/go/severity_filter.js --branch <branch> --hash <head> --old-hash <old> --date <YYYY-MM-DD>`. Check the recommendations against the ledger and add any missing decisions before saving. An empty detector result alone does not establish that all conventions are unchanged.
