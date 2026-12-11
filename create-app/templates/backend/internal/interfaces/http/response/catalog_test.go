package response

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	"github.com/gin-gonic/gin"
	"github.com/nicksnyder/go-i18n/v2/i18n"
)

func TestCatalogOwnershipAndTranslations(t *testing.T) {
	t.Parallel()
	owners := map[string]bool{}
	for prefix, owner := range domainPrefixes {
		if (prefix != 10 && prefix < 20) || prefix > 99 || owner == "" || owners[owner] {
			t.Errorf("invalid or duplicate domain: %d %q", prefix, owner)
		}
		owners[owner] = true
	}
	keys := map[string]bool{}
	for code, def := range catalog {
		owner, ok := domainPrefixes[int(code)/10000]
		if !ok || code%10000 == 0 || !strings.HasPrefix(def.key, owner+".") {
			t.Errorf("%d: invalid domain for %q", code, def.key)
		}
		if keys[def.key] || def.status < 400 || def.status >= 600 {
			t.Errorf("%d: duplicate key or invalid error status: %+v", code, def)
		}
		keys[def.key] = true
		for _, locale := range []string{"en", "zh-CN"} {
			localizer := i18n.NewLocalizer(messages, locale)
			msg, tag, err := localizer.LocalizeWithTag(&i18n.LocalizeConfig{MessageID: def.key})
			if err != nil || tag.String() != locale || strings.TrimSpace(msg) == "" {
				t.Errorf("%d: missing usable %s translation: %q, %v", code, locale, msg, err)
			}
		}
	}
}

func TestLocalizedErrorContract(t *testing.T) {
	t.Parallel()
	for _, tc := range []struct{ accept, language, want string }{
		{"en-GB", "en", "Please sign in to continue."},
		{"en;q=0.1, zh-CN;q=0.9", "zh-CN", "请先登录，再继续操作。"},
		{"fr", "en", "Please sign in to continue."},
		{"", "en", "Please sign in to continue."},
	} {
		t.Run(tc.accept, func(t *testing.T) {
			t.Parallel()
			rec := httptest.NewRecorder()
			c, _ := gin.CreateTestContext(rec)
			c.Request = httptest.NewRequestWithContext(t.Context(), http.MethodGet, "/", nil)
			c.Request.Header.Set("Accept-Language", tc.accept)
			ErrorWithDetail(c, Unauthenticated, map[string]string{"field": "session"})
			var body struct {
				Code    int
				Message string
				Detail  map[string]string
			}
			if err := json.Unmarshal(rec.Body.Bytes(), &body); err != nil {
				t.Fatal(err)
			}
			if rec.Code != http.StatusUnauthorized || body.Code != 100002 || body.Message != tc.want {
				t.Fatalf("unexpected response: %d %s", rec.Code, rec.Body)
			}
			if body.Detail["field"] != "session" || rec.Header().Get("Content-Language") != tc.language ||
				rec.Header().Get("Vary") != "Accept-Language" {
				t.Fatalf("unexpected detail or headers: %v %v", body.Detail, rec.Header())
			}
		})
	}
}

func TestUnregisteredCodeFallsBackSafely(t *testing.T) {
	t.Parallel()
	rec := httptest.NewRecorder()
	c, _ := gin.CreateTestContext(rec)
	c.Request = httptest.NewRequestWithContext(t.Context(), http.MethodGet, "/", nil)
	ErrorWithDetail(c, 0, "private details")
	var body Envelope
	if err := json.Unmarshal(rec.Body.Bytes(), &body); err != nil {
		t.Fatal(err)
	}
	if rec.Code != http.StatusInternalServerError || body.Code != 100005 || body.Detail != nil || body.Message == "" {
		t.Fatalf("unexpected fallback: %d %s", rec.Code, rec.Body)
	}
}
