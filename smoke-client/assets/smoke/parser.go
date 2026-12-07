package main

import (
	"bufio"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"
)

// Decision is what an adapter's DecodeObject / DecodeArray returns
// alongside the input value. Zero-value means Proceed.
type Decision struct {
	skip   bool
	reason string
}

// Proceed tells the runner: this row decoded fine, call Run.
func Proceed() Decision { return Decision{} }

// Skip tells the runner: this row decoded fine, but do not call Run.
// The row lands in skipped.jsonl with skip_stage="decode" and the reason.
func Skip(reason string) Decision { return Decision{skip: true, reason: reason} }

// ErrSkip lets adapter.Run signal a late skip — the input was accepted
// but the entry function itself decided the row is not-applicable.
type ErrSkip struct{ Reason string }

func (e *ErrSkip) Error() string { return "smoke: skip: " + e.Reason }

func asSkip(err error) *ErrSkip {
	var s *ErrSkip
	if errors.As(err, &s) {
		return s
	}
	return nil
}

type row struct {
	lineNum int
	mode    string // "object" or "array"
	input   any    // whatever adapter.Decode* returned
}

type parsedRow struct {
	Line  int    `json:"line"`
	Mode  string `json:"mode"`
	Input any    `json:"input"`
}

type resultRow struct {
	Line   int    `json:"line"`
	Mode   string `json:"mode"`
	Input  any    `json:"input"`
	Output any    `json:"output"`
}

type skippedRow struct {
	Line       int    `json:"line"`
	Mode       string `json:"mode"`
	Input      any    `json:"input,omitempty"`
	SkipStage  string `json:"skip_stage"`
	SkipReason string `json:"skip_reason"`
}

type failureRow struct {
	Line       int    `json:"line"`
	Mode       string `json:"mode"`
	Input      any    `json:"input,omitempty"`
	ErrorStage string `json:"error_stage"`
	Error      string `json:"error"`
}

type outputSet struct {
	parsed, results, skipped, failures string
}

func outputPaths(outDir, inputPath string) outputSet {
	base := filepath.Base(inputPath)
	for _, ext := range []string{".jsonl", ".ndjson", ".json"} {
		if stripped, ok := strings.CutSuffix(base, ext); ok {
			base = stripped
			break
		}
	}
	join := func(suffix string) string { return filepath.Join(outDir, base+suffix) }
	return outputSet{
		parsed:   join(".parsed.jsonl"),
		results:  join(".results.jsonl"),
		skipped:  join(".skipped.jsonl"),
		failures: join(".failures.jsonl"),
	}
}

type parseResult struct {
	Row     *row
	Skipped *skippedRow
	Failure *failureRow
}

func eachLine(path string, limit int, fn func(parseResult) bool) error {
	f, err := os.Open(path)
	if err != nil {
		return fmt.Errorf("open input: %w", err)
	}
	defer f.Close()

	sc := bufio.NewScanner(f)
	sc.Buffer(make([]byte, 0, 1<<16), 16<<20)

	accepted := 0
	lineNum := 0
	for sc.Scan() {
		lineNum++
		line := trimSpaceBytes(sc.Bytes())
		if len(line) == 0 {
			continue
		}

		res := decodeOne(line, lineNum)
		if !fn(res) {
			return nil
		}
		if res.Row != nil {
			accepted++
			if limit > 0 && accepted >= limit {
				return nil
			}
		}
	}
	if err := sc.Err(); err != nil {
		return fmt.Errorf("scan input: %w", err)
	}
	return nil
}

func decodeOne(line []byte, lineNum int) parseResult {
	switch line[0] {
	case '{':
		in, dec, err := DecodeObject(line, lineNum)
		return classifyDecode(lineNum, "object", in, dec, err)
	case '[':
		if DecodeArray == nil {
			return parseResult{Failure: &failureRow{
				Line: lineNum, Mode: "array",
				ErrorStage: "decode",
				Error:      "adapter does not implement DecodeArray (Mode B disabled)",
			}}
		}
		in, dec, err := DecodeArray(line, lineNum)
		return classifyDecode(lineNum, "array", in, dec, err)
	default:
		return parseResult{Failure: &failureRow{
			Line: lineNum, Mode: "unknown",
			ErrorStage: "decode",
			Error: fmt.Sprintf("unrecognised JSONL shape (first char %q); "+
				"expected '{' or '['", string(line[0])),
		}}
	}
}

func classifyDecode(lineNum int, mode string, in any, dec Decision, err error) parseResult {
	if err != nil {
		return parseResult{Failure: &failureRow{
			Line: lineNum, Mode: mode,
			ErrorStage: "decode",
			Error:      err.Error(),
		}}
	}
	if dec.skip {
		return parseResult{Skipped: &skippedRow{
			Line: lineNum, Mode: mode,
			Input:      in,
			SkipStage:  "decode",
			SkipReason: dec.reason,
		}}
	}
	if in == nil {
		return parseResult{Failure: &failureRow{
			Line: lineNum, Mode: mode,
			ErrorStage: "decode",
			Error:      "adapter returned nil input without Skip or error",
		}}
	}
	return parseResult{Row: &row{lineNum: lineNum, mode: mode, input: in}}
}

func trimSpaceBytes(b []byte) []byte {
	i := 0
	for i < len(b) && (b[i] == ' ' || b[i] == '\t' || b[i] == '\r' || b[i] == '\n') {
		i++
	}
	j := len(b)
	for j > i && (b[j-1] == ' ' || b[j-1] == '\t' || b[j-1] == '\r' || b[j-1] == '\n') {
		j--
	}
	return b[i:j]
}

func runDry(ctx context.Context, inputPath, outDir string, limit int) error {
	_ = ctx

	out := outputPaths(outDir, inputPath)
	parsedF, err := os.Create(out.parsed)
	if err != nil {
		return fmt.Errorf("create parsed.jsonl: %w", err)
	}
	defer parsedF.Close()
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

	var nOK, nSkip, nFail int
	scanErr := eachLine(inputPath, limit, func(r parseResult) bool {
		switch {
		case r.Row != nil:
			nOK++
			logWriteJSONL(parsedF, parsedRow{Line: r.Row.lineNum, Mode: r.Row.mode, Input: r.Row.input})
		case r.Skipped != nil:
			nSkip++
			logWriteJSONL(skippedF, r.Skipped)
		case r.Failure != nil:
			nFail++
			logWriteJSONL(failuresF, r.Failure)
		}
		return true
	})
	if scanErr != nil {
		return scanErr
	}

	fmt.Fprintf(os.Stdout,
		"[%s dry] rows=%d skipped=%d failed=%d  (parsed=%s skipped=%s failures=%s)\n",
		binaryName, nOK, nSkip, nFail, out.parsed, out.skipped, out.failures)
	if nOK == 0 {
		return fmt.Errorf("no accepted rows in %s", inputPath)
	}
	return nil
}

func writeJSONL(w io.Writer, v any) error {
	enc := json.NewEncoder(w)
	enc.SetEscapeHTML(false)
	return enc.Encode(v)
}

func logWriteJSONL(w io.Writer, v any) {
	if err := writeJSONL(w, v); err != nil {
		fmt.Fprintf(os.Stderr, "%s: write jsonl: %v\n", binaryName, err)
	}
}
