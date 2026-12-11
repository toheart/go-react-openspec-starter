# Go Code Style Guide

后端 Go 编码规范以 `openspec/specs/backend-go-style/spec.md` 为唯一真相源，本文件仅作快速导览，不再维护重复细则。

## 分层查阅

| 需求 | 查阅位置 |
|---|---|
| 编码瞬间必须遵守的硬约束与范例锚点 | [`backend/AGENTS.md`](../backend/AGENTS.md) |
| 完整 Go 编码、日志、错误、配置规范（唯一真相源） | [`openspec/specs/backend-go-style/spec.md`](../openspec/specs/backend-go-style/spec.md) |
| 机器自动守护的静态检查规则（含 DDD 分层 `depguard`、`forbidigo`、`sloglint`） | [`backend/.golangci.yml`](../backend/.golangci.yml) |

## 本地校验命令

```bash
cd backend && make check
```
