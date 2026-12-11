# API Conventions

HTTP API 契约规范以 `openspec/specs/api-conventions/spec.md` 为唯一真相源，本文件仅作快速导览，不再维护重复细则。

## 分层查阅

| 需求 | 查阅位置 |
|---|---|
| 编码时的 API 响应、错误码硬约束与范例锚点 | [`backend/AGENTS.md`](../backend/AGENTS.md) |
| 完整 API 版本、统一响应、错误码与分页规范（唯一真相源） | [`openspec/specs/api-conventions/spec.md`](../openspec/specs/api-conventions/spec.md) |
| 后端标杆实现（Envelope 与 Handler） | `backend/internal/interfaces/http/response/response.go`、`backend/internal/interfaces/http/handler/sample_handler.go` |
| 前端对应契约与错误封装 | `frontend/src/types/api.ts`、`frontend/src/services/api.ts` |

## 新增错误时怎么分域

1. 先确定用户能做什么。未登录统一用 `100002`，无权限统一用 `100003`。数据库驱动异常只在服务端记录，客户端收到 `100005`。
2. 如果某个业务条件需要独立处理，由条件所属领域分配六位码。例如派生仓库新增用户注册，邮箱已占用时用户可以换邮箱或登录。若登记表中的 `21` 空闲，可为 `user` 登记 `21`，用 `210001 / HTTP 409` 表示该条件。此为分配示例，模板仅预留 `20=sample` 业务段。
3. 在 [错误目录](../backend/internal/interfaces/http/response/catalog.go) 登记码段、常量、HTTP 状态和中英文提示。Handler 将领域错误映射为常量。前端直接展示返回的 `message`，确实需要专门交互时才按 `code` 分支。
4. 补上真实 Handler 路径的失败测试，通过 `make check` 验证码段、译文和响应契约。完整规则见 [API OpenSpec](../openspec/specs/api-conventions/spec.md)。

## 可选：接入 OpenAPI / Swagger

模板默认不绑定 `swaggo/swag`。如需启用，可安装 `swag` 并在 `backend/cmd/main.go` 添加元数据注解，生成产物输出到 `backend/docs/`（见 `backend/docs/README.md`）。
