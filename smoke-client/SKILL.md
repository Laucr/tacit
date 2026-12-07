---
name: smoke-client
description: Scaffold a standalone Go smoke-test client for one in-process Go function or live HTTP endpoint. Replays JSONL inputs without booting the surrounding service and writes parsed, results, skipped, and failures JSONL artifacts; -dry-run decodes only with no network calls.
---

# Smoke Client — Standalone Go Smoke Harness

Scaffolds a one-path operator smoke binary into `<target-repo>/smoke/`. Standalone (outside `.claude/` and context ledger).

## When to Use / Skip
- **Use:** exercising one Go function or live HTTP endpoint against real dependencies via JSONL replay without booting the full service.
- **Do not use:** unit tests, load tests, streaming/WebSocket endpoints, or diagnosing an already-observed failure (use `inquest`).

## Workflow
1. **Pick recipe & gather facts:**
   - `--recipe http`: live HTTP server (drop-in `assets/http/adapter.go`; registers `-base-url`, `-method`, `-timeout`, `-header` via `init()`).
   - `--recipe in-process`: Go function under test; gather entry signature, JSONL input shape (Mode A `{...}`, optional Mode B `[...]`), skip criteria, `Setup` config/clients, and JSON-serializable output.
2. **Scaffold verified assets (do not transcribe boilerplate by hand):**
   `bash smoke-client/scripts/scaffold.sh --recipe <in-process|http> <target-repo>`
   - Generic files (`main.go`, `parser.go`, `runner.go`) are stdlib-only and tested in `smoke-client/assets/smoke/smoke_test.go`.
3. **Implement `smoke/adapter.go` (in-process only):**
   - Implement `DecodeObject([]byte, int) (any, Decision, error)`, optional `var DecodeArray`, `Setup(context.Context, string) error`, and `Run(context.Context, any) (any, error)`.
   - Shape `Input` for diff legibility; prefer `Skip(reason)` / `&ErrSkip{Reason}` for intentional non-applicable rows and `error` for real failures. Never call `os.Exit`/`log.Fatal` or leak goroutines past `Run`.
   - Author 3–20 representative rows in `smoke/testdata/sample_input.jsonl` (happy path + skip + Mode B if enabled).
4. **Verify offline ONLY:**
   - Run `go vet ./smoke/...`, `./smoke/build.sh`, and `./smoke/bin/smoke -input=smoke/testdata/sample_input.jsonl -dry-run`.
   - **Never auto-run the online command** — print it for the operator to authorize (may hit staging/paid APIs).
