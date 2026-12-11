package httpserver

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"io"
	"log/slog"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	domainsample "github.com/toheart/go-react-openspec-starter/backend/internal/domain/sample"

	appsample "github.com/toheart/go-react-openspec-starter/backend/internal/application/sample"
	"github.com/toheart/go-react-openspec-starter/backend/internal/infrastructure/storage/memory"
	"github.com/toheart/go-react-openspec-starter/backend/internal/interfaces/http/handler"

	"github.com/toheart/go-react-openspec-starter/backend/conf"
)

type envelope[T any] struct {
	Code    int    `json:"code"`
	Message string `json:"message"`
	Data    T      `json:"data"`
}

type samplePayload struct {
	ID       string `json:"id"`
	Name     string `json:"name"`
	Summary  string `json:"summary"`
	Category string `json:"category"`
	Status   string `json:"status"`
	Updated  string `json:"updatedAt"`
}

func TestServerSampleRoutes(t *testing.T) {
	t.Parallel()

	server := buildTestServer(memory.NewSampleRepository(), io.Discard)

	t.Run("healthz uses the shared response envelope", func(t *testing.T) {
		t.Parallel()

		request := httptest.NewRequestWithContext(t.Context(), http.MethodGet, "/healthz", nil)
		recorder := httptest.NewRecorder()

		server.server.Handler.ServeHTTP(recorder, request)

		if recorder.Code != http.StatusOK {
			t.Fatalf("expected status 200, got %d", recorder.Code)
		}

		var payload envelope[map[string]string]
		if err := json.Unmarshal(recorder.Body.Bytes(), &payload); err != nil {
			t.Fatalf("unmarshal healthz response: %v", err)
		}

		if payload.Code != 0 {
			t.Fatalf("expected business code 0, got %d", payload.Code)
		}

		if payload.Message != "success" {
			t.Fatalf("expected message success, got %q", payload.Message)
		}

		if payload.Data["status"] != "ok" {
			t.Fatalf("expected health status ok, got %q", payload.Data["status"])
		}
	})

	t.Run("sample route returns starter sample items", func(t *testing.T) {
		t.Parallel()

		request := httptest.NewRequestWithContext(t.Context(), http.MethodGet, "/api/v1/samples", nil)
		recorder := httptest.NewRecorder()

		server.server.Handler.ServeHTTP(recorder, request)

		if recorder.Code != http.StatusOK {
			t.Fatalf("expected status 200, got %d", recorder.Code)
		}

		var payload envelope[[]samplePayload]
		if err := json.Unmarshal(recorder.Body.Bytes(), &payload); err != nil {
			t.Fatalf("unmarshal sample response: %v", err)
		}

		if payload.Code != 0 {
			t.Fatalf("expected business code 0, got %d", payload.Code)
		}

		if payload.Message != "success" {
			t.Fatalf("expected message success, got %q", payload.Message)
		}

		if len(payload.Data) != 3 {
			t.Fatalf("expected 3 sample items, got %d", len(payload.Data))
		}

		if payload.Data[0].ID == "" || payload.Data[0].Name == "" {
			t.Fatalf("expected first sample item to contain id and name")
		}
	})
}

func buildTestServer(repo domainsample.Repository, logs io.Writer) *Server {
	cfg := conf.Config{
		App: conf.AppConfig{
			Name:    "go-react-openspec-starter",
			RunMode: "test",
		},
		HTTP: conf.HTTPConfig{
			Host: "127.0.0.1",
			Port: 8080,
		},
	}

	logger := slog.New(slog.NewTextHandler(logs, nil))
	service := appsample.NewService(repo)
	sampleHandler := handler.NewSampleHandler(service, logger)

	return New(cfg, logger, sampleHandler)
}

type unavailableSamples struct{}

func (unavailableSamples) List(context.Context) ([]domainsample.Sample, error) {
	return nil, errors.New("private database diagnostics")
}

func TestSampleFailure(t *testing.T) {
	t.Parallel()
	var logs bytes.Buffer
	server := buildTestServer(unavailableSamples{}, &logs)
	request := httptest.NewRequestWithContext(t.Context(), http.MethodGet, "/api/v1/samples", nil)
	request.Header.Set("Accept-Language", "en;q=0.3, zh-CN;q=0.9")
	rec := httptest.NewRecorder()
	server.server.Handler.ServeHTTP(rec, request)
	var body envelope[any]
	if err := json.Unmarshal(rec.Body.Bytes(), &body); err != nil {
		t.Fatal(err)
	}
	if rec.Code != http.StatusInternalServerError || body.Code != 100005 || !strings.Contains(body.Message, "当前状态") {
		t.Fatalf("unexpected sample error: %d %s", rec.Code, rec.Body)
	}
	if strings.Contains(rec.Body.String(), "database") ||
		!strings.Contains(logs.String(), "private database diagnostics") {
		t.Fatal("expected diagnostics only in logs")
	}
}

func TestMissingRoute(t *testing.T) {
	t.Parallel()
	server := buildTestServer(memory.NewSampleRepository(), io.Discard)
	rec := httptest.NewRecorder()
	request := httptest.NewRequestWithContext(t.Context(), http.MethodGet, "/api/v1/missing", nil)
	server.server.Handler.ServeHTTP(rec, request)
	var body envelope[any]
	if err := json.Unmarshal(rec.Body.Bytes(), &body); err != nil {
		t.Fatal(err)
	}
	if rec.Code != http.StatusNotFound || body.Code != 100004 || rec.Header().Get("Content-Language") != "en" {
		t.Fatalf("unexpected not found response: %d %s", rec.Code, rec.Body)
	}
}

type panickingSamples struct{}

func (panickingSamples) List(context.Context) ([]domainsample.Sample, error) {
	panic("private panic details")
}

func TestRecoveryReturnsLocalizedError(t *testing.T) {
	t.Parallel()
	server := buildTestServer(panickingSamples{}, io.Discard)
	request := httptest.NewRequestWithContext(t.Context(), http.MethodGet, "/api/v1/samples", nil)
	request.Header.Set("Accept-Language", "zh-CN")
	rec := httptest.NewRecorder()
	server.server.Handler.ServeHTTP(rec, request)
	var body envelope[any]
	if err := json.Unmarshal(rec.Body.Bytes(), &body); err != nil {
		t.Fatal(err)
	}
	if rec.Code != http.StatusInternalServerError || body.Code != 100005 ||
		rec.Header().Get("Content-Language") != "zh-CN" {
		t.Fatalf("unexpected panic response: %d %s", rec.Code, rec.Body)
	}
	if strings.Contains(rec.Body.String(), "panic") || body.Message == "" {
		t.Fatalf("unexpected user message: %s", rec.Body)
	}
}
