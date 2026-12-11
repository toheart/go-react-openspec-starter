package response

import (
	"net/http"

	"github.com/gin-gonic/gin"
	"github.com/nicksnyder/go-i18n/v2/i18n"
	"golang.org/x/text/language"
)

type Envelope struct {
	Code    int    `json:"code"`
	Message string `json:"message"`
	Data    any    `json:"data,omitempty"`
	Detail  any    `json:"detail,omitempty"`
}

func Success(c *gin.Context, data any) {
	c.JSON(http.StatusOK, Envelope{
		Code:    0,
		Message: "success",
		Data:    data,
	})
}

func Error(c *gin.Context, code Code) {
	ErrorWithDetail(c, code, nil)
}

func ErrorWithDetail(c *gin.Context, code Code, detail any) {
	def, ok := catalog[code]
	if !ok {
		code, def, detail = Internal, catalog[Internal], nil
	}
	localizer := i18n.NewLocalizer(messages, c.GetHeader("Accept-Language"))
	message, tag, err := localizer.LocalizeWithTag(&i18n.LocalizeConfig{MessageID: def.key})
	if err != nil {
		message, tag = def.en, language.English
	}
	c.Writer.Header().Add("Vary", "Accept-Language")
	c.Header("Content-Language", tag.String())
	c.JSON(def.status, Envelope{
		Code:    int(code),
		Message: message,
		Detail:  detail,
	})
}
