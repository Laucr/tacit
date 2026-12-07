package main

import (
	"context"
	"fmt"
	"os"
)

func runOnline(ctx context.Context, inputPath, outDir string, limit int) error {
	out := outputPaths(outDir, inputPath)

	parsedF, err := os.Create(out.parsed)
	if err != nil {
		return fmt.Errorf("create parsed.jsonl: %w", err)
	}
	defer parsedF.Close()
	resultsF, err := os.Create(out.results)
	if err != nil {
		return fmt.Errorf("create results.jsonl: %w", err)
	}
	defer resultsF.Close()
	skippedF, err := os.Create(out.skipped)
	if err != nil {
		return fmt.Errorf("create skipped.jsonl: %w", err)
	}
	defer skippedF.Close()
	failuresF, err := os.Create(out.failures)
	if err != nil {
		return fmt.Errorf("create failures.jsonl: %w", err)
	}
	defer failuresF.Close()

	var nOK, nSkipDecode, nSkipRun, nFailDecode, nFailRun int
	var acceptedTotal int

	scanErr := eachLine(inputPath, limit, func(r parseResult) bool {
		switch {
		case r.Failure != nil:
			nFailDecode++
			_ = writeJSONL(failuresF, r.Failure)
			logLine(r.Failure.Line, r.Failure.Mode, "FAIL", "decode: "+r.Failure.Error)
			return true

		case r.Skipped != nil:
			nSkipDecode++
			_ = writeJSONL(skippedF, r.Skipped)
			logLine(r.Skipped.Line, r.Skipped.Mode, "SKIP", "decode: "+r.Skipped.SkipReason)
			return true

		case r.Row != nil:
			acceptedTotal++
			_ = writeJSONL(parsedF, parsedRow{
				Line:  r.Row.lineNum,
				Mode:  r.Row.mode,
				Input: r.Row.input,
			})

			output, runErr := Run(ctx, r.Row.input)

			switch {
			case runErr != nil:
				if skip := asSkip(runErr); skip != nil {
					nSkipRun++
					_ = writeJSONL(skippedF, skippedRow{
						Line:       r.Row.lineNum,
						Mode:       r.Row.mode,
						Input:      r.Row.input,
						SkipStage:  "run",
						SkipReason: skip.Reason,
					})
					logLine(r.Row.lineNum, r.Row.mode, "SKIP", "run: "+skip.Reason)
					return true
				}
				nFailRun++
				_ = writeJSONL(failuresF, failureRow{
					Line:       r.Row.lineNum,
					Mode:       r.Row.mode,
					Input:      r.Row.input,
					ErrorStage: "run",
					Error:      runErr.Error(),
				})
				logLine(r.Row.lineNum, r.Row.mode, "FAIL", "run: "+runErr.Error())

			default:
				nOK++
				_ = writeJSONL(resultsF, resultRow{
					Line:   r.Row.lineNum,
					Mode:   r.Row.mode,
					Input:  r.Row.input,
					Output: output,
				})
				logLine(r.Row.lineNum, r.Row.mode, "OK", "")
			}
			return true
		}
		return true
	})
	if scanErr != nil {
		return scanErr
	}

	fmt.Fprintf(os.Stdout,
		"[%s] accepted=%d success=%d skipped(decode+run)=%d+%d failed(decode+run)=%d+%d\n"+
			"  parsed=%s\n  results=%s\n  skipped=%s\n  failures=%s\n",
		binaryName,
		acceptedTotal, nOK,
		nSkipDecode, nSkipRun,
		nFailDecode, nFailRun,
		out.parsed, out.results, out.skipped, out.failures)

	if acceptedTotal == 0 {
		return fmt.Errorf("no accepted rows in %s", inputPath)
	}
	return nil
}

func logLine(line int, mode, status, detail string) {
	if detail == "" {
		fmt.Fprintf(os.Stdout, "line=%d mode=%s status=%s\n", line, mode, status)
		return
	}
	fmt.Fprintf(os.Stdout, "line=%d mode=%s status=%s detail=%q\n", line, mode, status, detail)
}
