package main

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"net/http"
	"net/url"
	"strings"
	"time"
)

var (
	flagBaseURL       *string
	flagDefaultMethod *string
	flagTimeout       *time.Duration
	flagHeader        *string

	adapterBaseURL        string
	adapterDefaultMethod  string
	adapterTimeout        time.Duration
	adapterDefaultHeaders map[string]string
)

func init() {
	flagBaseURL = flag.String("base-url", "",
		"HTTP base URL, e.g. https://api.staging.example.com. Required in online mode.")
	flagDefaultMethod = flag.String("method", "POST",
		"Default HTTP method when a row does not specify one.")
	flagTimeout = flag.Duration("timeout", 30*time.Second,
		"Per-request timeout.")
	flagHeader = flag.String("header", "",
		"Comma-separated K:V default headers applied to every request. Per-row headers override.")
}

type Input struct {
	Method         string            `json:"method,omitempty"`
	Path           string            `json:"path"`
	Query          map[string]string `json:"query,omitempty"`
	Headers        map[string]string `json:"headers,omitempty"`
	Body           json.RawMessage   `json:"body,omitempty"`
	AcceptStatuses []int             `json:"accept_statuses,omitempty"`
	SkipStatuses   []int             `json:"skip_statuses,omitempty"`
}

type Output struct {
	Status     int                 `json:"status"`
	StatusText string              `json:"status_text"`
	Headers    map[string][]string `json:"headers"`
	Body       any                 `json:"body,omitempty"`
	BodyRaw    string              `json:"body_raw,omitempty"`
	Elapsed    string              `json:"elapsed"`
}

func DecodeObject(line []byte, lineNum int) (any, Decision, error) {
	_ = lineNum
	var in Input
	if err := json.Unmarshal(line, &in); err != nil {
		return nil, Decision{}, fmt.Errorf("unmarshal request: %w", err)
	}
	if in.Path == "" {
		return nil, Decision{}, errors.New("path is required")
	}
	return &in, Proceed(), nil
}

var DecodeArray func([]byte, int) (any, Decision, error) = func(line []byte, lineNum int) (any, Decision, error) {
	_ = lineNum
	var parts []json.RawMessage
	if err := json.Unmarshal(line, &parts); err != nil {
		return nil, Decision{}, err
	}
	if len(parts) < 2 {
		return nil, Decision{}, errors.New("array form requires at least [method, path]")
	}
	in := &Input{}
	if err := json.Unmarshal(parts[0], &in.Method); err != nil {
		return nil, Decision{}, fmt.Errorf("part[0] method: %w", err)
	}
	if err := json.Unmarshal(parts[1], &in.Path); err != nil {
		return nil, Decision{}, fmt.Errorf("part[1] path: %w", err)
	}
	if len(parts) >= 3 && len(parts[2]) > 0 && string(parts[2]) != "null" {
		in.Body = parts[2]
	}
	if len(parts) >= 4 && len(parts[3]) > 0 && string(parts[3]) != "null" {
		if err := json.Unmarshal(parts[3], &in.Headers); err != nil {
			return nil, Decision{}, fmt.Errorf("part[3] headers: %w", err)
		}
	}
	return in, Proceed(), nil
}

var httpClient *http.Client

func Setup(ctx context.Context, configPath string) error {
	_ = ctx
	_ = configPath
	if flagBaseURL != nil && *flagBaseURL != "" {
		adapterBaseURL = *flagBaseURL
	}
	if flagDefaultMethod != nil && *flagDefaultMethod != "" {
		adapterDefaultMethod = *flagDefaultMethod
	}
	if flagTimeout != nil && *flagTimeout > 0 {
		adapterTimeout = *flagTimeout
	}
	if flagHeader != nil && *flagHeader != "" {
		adapterDefaultHeaders = parseHeaderFlag(*flagHeader)
	}

	if adapterBaseURL == "" {
		return errors.New("-base-url is required in online mode")
	}
	if _, err := url.Parse(adapterBaseURL); err != nil {
		return fmt.Errorf("bad -base-url: %w", err)
	}
	if adapterDefaultMethod == "" {
		adapterDefaultMethod = "POST"
	}
	if adapterTimeout <= 0 {
		adapterTimeout = 30 * time.Second
	}
	httpClient = &http.Client{Timeout: adapterTimeout}
	return nil
}

var defaultAcceptStatuses = []int{200, 201, 202, 204}

func Run(ctx context.Context, in any) (any, error) {
	input, ok := in.(*Input)
	if !ok || input == nil {
		return nil, errors.New("unexpected nil or invalid input type")
	}
	req, err := buildRequest(ctx, input)
	if err != nil {
		return nil, err
	}

	start := time.Now()
	resp, err := httpClient.Do(req)
	elapsed := time.Since(start)
	if err != nil {
		return nil, fmt.Errorf("http.Do: %w", err)
	}
	defer resp.Body.Close()

	bodyBytes, err := io.ReadAll(resp.Body)
	if err != nil {
		return nil, fmt.Errorf("read body: %w", err)
	}

	out := &Output{
		Status:     resp.StatusCode,
		StatusText: resp.Status,
		Headers:    resp.Header,
		Elapsed:    elapsed.String(),
	}

	if len(bodyBytes) > 0 {
		if looksJSON(resp.Header.Get("Content-Type"), bodyBytes) {
			var parsed any
			if json.Unmarshal(bodyBytes, &parsed) == nil {
				out.Body = parsed
			} else {
				out.BodyRaw = string(bodyBytes)
			}
		} else {
			out.BodyRaw = string(bodyBytes)
		}
	}

	if containsInt(input.SkipStatuses, resp.StatusCode) {
		return nil, &ErrSkip{Reason: fmt.Sprintf("status=%d (matches skip_statuses)", resp.StatusCode)}
	}

	accept := input.AcceptStatuses
	if len(accept) == 0 {
		accept = defaultAcceptStatuses
	}
	if !containsInt(accept, resp.StatusCode) {
		return out, fmt.Errorf("unexpected status %d %s (body=%s)",
			resp.StatusCode, resp.Status, truncate(bodyBytes, 400))
	}
	return out, nil
}

func buildRequest(ctx context.Context, in *Input) (*http.Request, error) {
	method := in.Method
	if method == "" {
		method = adapterDefaultMethod
	}

	target, err := url.Parse(strings.TrimRight(adapterBaseURL, "/") + "/" + strings.TrimLeft(in.Path, "/"))
	if err != nil {
		return nil, fmt.Errorf("build url: %w", err)
	}
	if len(in.Query) > 0 {
		q := target.Query()
		for k, v := range in.Query {
			q.Set(k, v)
		}
		target.RawQuery = q.Encode()
	}

	var body io.Reader
	if len(in.Body) > 0 && string(in.Body) != "null" {
		body = bytes.NewReader(in.Body)
	}

	req, err := http.NewRequestWithContext(ctx, method, target.String(), body)
	if err != nil {
		return nil, err
	}

	for k, v := range adapterDefaultHeaders {
		req.Header.Set(k, v)
	}
	for k, v := range in.Headers {
		req.Header.Set(k, v)
	}
	if body != nil && req.Header.Get("Content-Type") == "" {
		req.Header.Set("Content-Type", "application/json")
	}
	return req, nil
}

func parseHeaderFlag(raw string) map[string]string {
	out := map[string]string{}
	for _, pair := range strings.Split(raw, ",") {
		pair = strings.TrimSpace(pair)
		if pair == "" {
			continue
		}
		k, v, ok := strings.Cut(pair, ":")
		if !ok {
			continue
		}
		out[strings.TrimSpace(k)] = strings.TrimSpace(v)
	}
	return out
}

func containsInt(xs []int, x int) bool {
	for _, v := range xs {
		if v == x {
			return true
		}
	}
	return false
}

func looksJSON(contentType string, body []byte) bool {
	if strings.Contains(contentType, "json") {
		return true
	}
	trimmed := bytes.TrimSpace(body)
	return len(trimmed) > 0 && (trimmed[0] == '{' || trimmed[0] == '[')
}

func truncate(b []byte, n int) string {
	if len(b) <= n {
		return string(b)
	}
	return string(b[:n]) + "…"
}
