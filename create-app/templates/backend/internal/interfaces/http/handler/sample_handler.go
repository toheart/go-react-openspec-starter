package handler

import (
	"log/slog"

	"github.com/gin-gonic/gin"

	appsample "github.com/toheart/go-react-openspec-starter/backend/internal/application/sample"
	"github.com/toheart/go-react-openspec-starter/backend/internal/interfaces/http/response"
)

type SampleHandler struct {
	service *appsample.Service
	logger  *slog.Logger
}

func NewSampleHandler(service *appsample.Service, logger *slog.Logger) *SampleHandler {
	return &SampleHandler{service: service, logger: logger}
}

func (h *SampleHandler) RegisterRoutes(router *gin.RouterGroup) {
	router.GET("/samples", h.List)
}

func (h *SampleHandler) List(c *gin.Context) {
	items, err := h.service.List(c.Request.Context())
	if err != nil {
		h.logger.ErrorContext(c.Request.Context(), "failed to list sample items", "error", err)
		response.Error(c, response.Internal)
		return
	}

	response.Success(c, items)
}
