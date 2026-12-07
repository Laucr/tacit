package main

import (
	"context"
	"encoding/json"
	"errors"
)

// Input is what the harness passes to Run and emits into every output JSONL row.
type Input struct {
	Payload json.RawMessage `json:"payload,omitempty"`
}

// DecodeObject parses a JSONL line starting with '{'.
func DecodeObject(line []byte, lineNum int) (any, Decision, error) {
	_ = line
	_ = lineNum
	return nil, Decision{}, errors.New("DecodeObject not implemented")
}

// DecodeArray parses a JSONL line starting with '['. Set to nil to disable Mode B.
var DecodeArray func([]byte, int) (any, Decision, error) = func(line []byte, lineNum int) (any, Decision, error) {
	_ = line
	_ = lineNum
	return nil, Decision{}, errors.New("DecodeArray not implemented")
}

// Setup runs once before the row loop in online mode (never under -dry-run).
func Setup(ctx context.Context, configPath string) error {
	_ = ctx
	_ = configPath
	return nil
}

// Run executes once per accepted row.
// Return (output, nil) on success, (nil, &ErrSkip{Reason: "..."}) for a late skip, or (nil, err) on failure.
func Run(ctx context.Context, in any) (any, error) {
	_ = ctx
	input, ok := in.(*Input)
	if !ok || input == nil {
		return nil, errors.New("unexpected nil or invalid input type")
	}
	return nil, errors.New("Run not implemented")
}
