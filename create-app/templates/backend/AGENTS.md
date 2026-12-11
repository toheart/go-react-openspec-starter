# Backend Rules (`backend/`)

本文件是进入 `backend/` 编码时的最小硬约束与范例索引。完整契约见仓库根 `openspec/specs/`。

## 架构与依赖方向（已由 `.golangci.yml` 的 `depguard` 强制守护）

- 分层：`internal/domain/` → `internal/application/` → `internal/interfaces/` → `internal/infrastructure/`
- `domain/` 不依赖 `application/`、`interfaces/`、`infrastructure/`、`wire/`、`net/http`
- `application/` 负责用例编排与跨域协调，只依赖 `domain/` 接口，不依赖 `interfaces/`、`infrastructure/`、`net/http`
- 所有依赖统一在 `internal/wire/container.go` 的 `BuildHTTPServer` 装配，禁止在 handler 或 service 内直接 `new` 基础设施实现

## API 响应与错误码

- 路由统一挂在 `/api/v1/` 前缀下，破坏性变更升大版本
- Handler 统一使用 `response.Success` / `response.Error` / `response.ErrorWithDetail` 输出 `Envelope`（`code` / `message` / `data` / 可选 `detail`）
- 业务错误码遵循 `XXYYYY`：`0` 表示成功，`10XXXX` 为通用错误（如 `100001` 参数无效、`100002` 未认证、`100003` 无权限、`100004` 未找到、`100005` 内部错误），`20XXXX`–`99XXXX` 按业务模块分配
- 码段归属、具名常量、HTTP 状态及中英文文案在 `internal/interfaces/http/response/catalog.go` 登记。按业务领域分段，`11`–`19` 保留，已发布的码不得改义或复用。
- 调用方式为 `response.Error(c, response.Forbidden)`；需要返回契约定义的安全字段时使用 `ErrorWithDetail`。Handler 用 `errors.Is/As` 匹配已知领域错误，未知异常记录日志后映射为 `response.Internal`。禁止向客户端输出底层错误文本。
- 新增失败分支须补 Handler 测试，验证 HTTP 状态、业务码和用户提示；后端 CI 同时运行错误目录完整性测试。
- 分页接口使用 `page`（从 1 开始，默认 1）与 `pageSize`（默认 20，最大 100）
- Swagger / OpenAPI 为可选扩展，项目未引入 `swaggo/swag` 前不强制写 Swagger 注解

## 错误处理

- 只用标准库 `errors` 与 `fmt.Errorf("context: %w", err)`，禁止引入 `github.com/pkg/errors`
- 每个错误只处理一次：**要么记录日志，要么向上返回**，不要既打日志又 `return err`
- 领域错误与 HTTP 状态码解耦；由 `interfaces/http/handler` 统一映射为 HTTP 状态码与业务错误码
- 哨兵错误用 `Err` 前缀，自定义错误类型用 `Error` 后缀；生产代码禁止用 `panic` 表达业务错误

## 日志

- 统一通过构造函数注入 `*slog.Logger`（由 `internal/logging.New` 创建），禁止使用 `fmt.Print*`、标准库 `log`、`logrus`、`zap`
- 有 `context.Context` 时使用 `logger.InfoContext(ctx, ...)` / `WarnContext` / `ErrorContext`；启动阶段无 `ctx` 时用 `logger.Info(...)`
- 日志消息用**英文小写静态短语**，不加句号、不拼接动态字符串；动态值通过 key-value 字段传递，错误字段键名固定为 `"error"`
- 等级语义：`DEBUG` 调试细节 / `INFO` 关键业务节点 / `WARN` 可自愈异常 / `ERROR` 需关注的失败

## 注释、配置与提交前检查

- 代码注释用**中文**，日志消息用**英文**
- 配置统一从 `conf.Config` 结构体注入读取，禁止在业务代码中直接调用 `os.Getenv`
- 修改 `backend/` 代码后必须通过：`cd backend && make check`（`fmt + lint + test + build`）

## 标杆范例锚点（不确定写法时先 Read）

| 场景 | 参考文件 |
|---|---|
| HTTP Handler 与路由注册 | `backend/internal/interfaces/http/handler/sample_handler.go` |
| 统一响应封装（`Envelope`） | `backend/internal/interfaces/http/response/response.go` |
| HTTP Server 与路由集成测试 | `backend/internal/interfaces/http/server.go`、`server_test.go` |
| Application Service 与错误包装 | `backend/internal/application/sample/service.go` |
| Domain 实体与仓储接口 | `backend/internal/domain/sample/sample.go` |
| 日志构建与结构化输出 | `backend/internal/logging/logger.go`、`backend/cmd/server.go` |
| 依赖装配 | `backend/internal/wire/container.go` |

## 完整规范真相源

- Go 编码规范：`openspec/specs/backend-go-style/spec.md`
- API 契约：`openspec/specs/api-conventions/spec.md`
- 测试规范：`openspec/specs/testing-standards/spec.md`
