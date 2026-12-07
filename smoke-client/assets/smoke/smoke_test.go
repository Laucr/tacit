package main

import (
	"go/parser"
	"go/token"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"testing"
)

func TestGenericFilesStdlibOnly(t *testing.T) {
	fset := token.NewFileSet()
	for _, name := range []string{"main.go", "parser.go", "runner.go"} {
		f, err := parser.ParseFile(fset, name, nil, parser.ImportsOnly)
		if err != nil {
			t.Fatalf("parse %s: %v", name, err)
		}
		for _, imp := range f.Imports {
			p := strings.Trim(imp.Path.Value, `"`)
			if strings.Contains(p, ".") {
				t.Errorf("%s imports non-stdlib package %q", name, p)
			}
		}
	}
}

func TestOutputPaths(t *testing.T) {
	got := outputPaths("/tmp/out", "/data/cases.jsonl")
	if got.parsed != "/tmp/out/cases.parsed.jsonl" ||
		got.results != "/tmp/out/cases.results.jsonl" ||
		got.skipped != "/tmp/out/cases.skipped.jsonl" ||
		got.failures != "/tmp/out/cases.failures.jsonl" {
		t.Fatalf("unexpected outputPaths: %+v", got)
	}
}

func TestScaffoldHTTPRecipeDryRun(t *testing.T) {
	dir := t.TempDir()
	if err := os.WriteFile(filepath.Join(dir, "go.mod"), []byte("module evalsmoke\n\ngo 1.21\n"), 0o644); err != nil {
		t.Fatal(err)
	}

	scaffold := filepath.Join("..", "..", "scripts", "scaffold.sh")
	if out, err := exec.Command("bash", scaffold, "--recipe", "http", dir).CombinedOutput(); err != nil {
		t.Fatalf("scaffold failed: %v\n%s", err, out)
	}

	vet := exec.Command("go", "vet", "./smoke/...")
	vet.Dir = dir
	if out, err := vet.CombinedOutput(); err != nil {
		t.Fatalf("go vet failed: %v\n%s", err, out)
	}

	build := exec.Command("./smoke/build.sh")
	build.Dir = dir
	if out, err := build.CombinedOutput(); err != nil {
		t.Fatalf("build.sh failed: %v\n%s", err, out)
	}

	outDir := filepath.Join(dir, "out-dry")
	dry := exec.Command("./smoke/bin/smoke",
		"-input=smoke/testdata/sample_input.jsonl",
		"-output-dir="+outDir,
		"-dry-run")
	dry.Dir = dir
	if out, err := dry.CombinedOutput(); err != nil {
		t.Fatalf("dry-run failed: %v\n%s", err, out)
	}
	parsedBytes, err := os.ReadFile(filepath.Join(outDir, "sample_input.parsed.jsonl"))
	if err != nil {
		t.Fatal(err)
	}
	if lines := strings.Split(strings.TrimSpace(string(parsedBytes)), "\n"); len(lines) != 6 {
		t.Fatalf("expected 6 parsed rows, got %d:\n%s", len(lines), parsedBytes)
	}
}

func TestScaffoldInProcessEndToEnd(t *testing.T) {
	dir := t.TempDir()
	if err := os.WriteFile(filepath.Join(dir, "go.mod"), []byte("module evalinproc\n\ngo 1.21\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	scaffold := filepath.Join("..", "..", "scripts", "scaffold.sh")
	if out, err := exec.Command("bash", scaffold, "--recipe", "in-process", dir).CombinedOutput(); err != nil {
		t.Fatalf("scaffold failed: %v\n%s", err, out)
	}

	adapterSrc := `package main

import (
	"context"
	"encoding/json"
	"errors"
)

type Input struct {
	Kind string ` + "`json:\"kind\"`" + `
	Val  int    ` + "`json:\"val\"`" + `
}

func DecodeObject(line []byte, _ int) (any, Decision, error) {
	var in Input
	if err := json.Unmarshal(line, &in); err != nil {
		return nil, Decision{}, err
	}
	if in.Kind == "ignore" {
		return nil, Skip("ignored kind"), nil
	}
	return &in, Proceed(), nil
}

var DecodeArray func([]byte, int) (any, Decision, error)

func Setup(context.Context, string) error { return nil }

func Run(_ context.Context, in any) (any, error) {
	v := in.(*Input)
	if v.Kind == "late-skip" {
		return nil, &ErrSkip{Reason: "not applicable"}
	}
	if v.Val < 0 {
		return nil, errors.New("negative val")
	}
	return map[string]int{"doubled": v.Val * 2}, nil
}
`
	if err := os.WriteFile(filepath.Join(dir, "smoke", "adapter.go"), []byte(adapterSrc), 0o644); err != nil {
		t.Fatal(err)
	}
	inputData := strings.Join([]string{
		`{"kind":"ok","val":21}`,
		`{"kind":"ignore","val":1}`,
		`{"kind":"late-skip","val":2}`,
		`{"kind":"ok","val":-5}`,
		`not-json`,
	}, "\n") + "\n"
	inputPath := filepath.Join(dir, "smoke", "testdata", "cases.jsonl")
	if err := os.WriteFile(inputPath, []byte(inputData), 0o644); err != nil {
		t.Fatal(err)
	}

	build := exec.Command("./smoke/build.sh")
	build.Dir = dir
	if out, err := build.CombinedOutput(); err != nil {
		t.Fatalf("build failed: %v\n%s", err, out)
	}

	outDir := filepath.Join(dir, "out")
	run := exec.Command("./smoke/bin/smoke", "-input="+inputPath, "-output-dir="+outDir)
	run.Dir = dir
	if out, err := run.CombinedOutput(); err != nil {
		t.Fatalf("online run failed: %v\n%s", err, out)
	}

	countLines := func(name string) int {
		b, err := os.ReadFile(filepath.Join(outDir, name))
		if err != nil {
			t.Fatalf("read %s: %v", name, err)
		}
		s := strings.TrimSpace(string(b))
		if s == "" {
			return 0
		}
		return len(strings.Split(s, "\n"))
	}

	if got := countLines("cases.parsed.jsonl"); got != 3 {
		t.Errorf("parsed=%d, want 3", got)
	}
	if got := countLines("cases.results.jsonl"); got != 1 {
		t.Errorf("results=%d, want 1", got)
	}
	if got := countLines("cases.skipped.jsonl"); got != 2 {
		t.Errorf("skipped=%d, want 2 (1 decode + 1 run)", got)
	}
	if got := countLines("cases.failures.jsonl"); got != 2 {
		t.Errorf("failures=%d, want 2 (1 decode + 1 run)", got)
	}
}
