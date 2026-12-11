package response

import (
	"net/http"

	"github.com/nicksnyder/go-i18n/v2/i18n"
	"golang.org/x/text/language"
)

// Code 是对外稳定的数值契约，已发布的编号不得改义或复用。
type Code int

const (
	InvalidParameter Code = 100001
	Unauthenticated  Code = 100002
	Forbidden        Code = 100003
	NotFound         Code = 100004
	Internal         Code = 100005
)

// 每个前缀只归一个领域所有。20 为 sample 预留，首个专用码从 200001 开始。
var domainPrefixes = map[int]string{
	10: "common",
	20: "sample",
}

type definition struct {
	key    string
	status int
	en     string
	zhCN   string
}

var catalog = map[Code]definition{
	InvalidParameter: {
		"common.invalid_parameter", http.StatusBadRequest,
		"Some input is invalid. Check your entries and try again.", "输入的参数有误，请检查后重新提交。",
	},
	Unauthenticated: {
		"common.unauthenticated", http.StatusUnauthorized,
		"Please sign in to continue.", "请先登录，再继续操作。",
	},
	Forbidden: {
		"common.forbidden", http.StatusForbidden,
		"You do not have permission for this action. Contact the resource owner.", "你没有执行此操作的权限，请联系资源负责人。",
	},
	NotFound: {
		"common.not_found", http.StatusNotFound,
		"The requested resource could not be found. Check the address.", "找不到请求的资源，请检查访问地址。",
	},
	Internal: {
		"common.internal", http.StatusInternalServerError,
		"The service encountered a problem. Check the current status before trying again.",
		"服务处理请求时遇到问题，请先确认当前状态，再决定是否重试。",
	},
}

// 启动时加载固定词典，请求期间只读。
var messages = buildMessages()

func buildMessages() *i18n.Bundle {
	bundle := i18n.NewBundle(language.English)
	zhCN := language.MustParse("zh-CN")
	for _, def := range catalog {
		bundle.MustAddMessages(language.English, &i18n.Message{ID: def.key, Other: def.en})
		bundle.MustAddMessages(zhCN, &i18n.Message{ID: def.key, Other: def.zhCN})
	}
	return bundle
}
