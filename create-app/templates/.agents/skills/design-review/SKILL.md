---
name: design-review
description: >
  架构级方案评审与 Bad Path 审查。在 feature-design 的 propose 之后、
  gate-design 之前由主流程执行。审查方案完整性、DDD 分层与数据模型一致性、
  bad path 覆盖度、任务执行契约，产出审查报告并把错误响应契约合并到 design.md。
  说「方案评审」「design review」「架构评审」「审查方案」时触发。
---

# 方案评审

主流程在 propose 后亲自评审，不委派，不改业务代码。写入评审报告并维护 design 的错误响应契约。

## 取证

读 `AGENTS.md`、`docs/README.md`、`docs/quickstart.md`、`docs/testing.md` 及 `openspec/specs/` 下的
backend-go-style、frontend-typescript-style、api-conventions、testing-standards 各自的 spec.md。
在 `openspec/changes/<change-name>/` 读 proposal、design、tasks、已有 specs、
`.orchestrator/explore-report.md` 和 `model-validation.md`。沿引用核对实际文件、符号与调用链，列出证据缺口。

## 完整性、分层与数据模型

逐项给出 OK、WARN 或 BLOCKER，标明依据和影响。

| 检查 | 判定 |
|---|---|
| C1～C3 | 目标明确、符合代码约束、任务覆盖 proposal 与 specs 全部变化 |
| C4～C6 | L3 占比 ≤30%，实现反模式具体，执行者无需再做设计决策 |
| M1～M2 | 模型与既有同类对齐，storage → Domain → Application → DTO → API → React 转换自然 |
| M3～M4 | ID、key、slug 和状态语义一致，新增同类实体或字段能低成本适配 |
| M5～M6 | 状态归属和读写方明确，无散落双写。domain 不依赖 infrastructure/interfaces，跨域编排位于 application |

涉及实体、存储、关系或 DTO 时优先依据模型调研核对 M1～M6。涉及规模变化时逐场景核实增长因素、
分页或批量上限、轮询和重试边界、真实验证方法。没有依据的时延结论不可采信。

## 错误响应契约

对每个功能点推演四维异常，按场景更新 `design.md` 的唯一「错误响应契约（design-review 产出，implement 必读）」段。
缺失时创建，复审时合并更新并保留无关内容。每条异常都要关联 AS，不能凭空补造错误语义。

| 维度 | AS / 入口 | 触发条件 | HTTP Status / Error Code | 处理与可观察结果 |
|---|---|---|---|---|
| 输入边界 | | 缺失、类型、越界 | | 校验、提示和兜底 |
| 状态冲突 | | 非法前态、重复提交 | | 幂等、实际状态、恢复 |
| 依赖失败 | | 超时、失败、部分成功 | | 降级、重试、补偿与日志级别 |
| 权限边界 | | 无权限或跨资源操作 | | 拒绝、隔离及副作用 |

HTTP 路径按 API 规范写确切状态码、业务错误码和处理方式。纯 React 交互或后台事件等非 HTTP 路径
在对应列注明 N/A 和原因，写清反馈、状态与副作用。不适用的维度也要说明依据。

## 逐场景和逐任务检查

建立 AS → Task → 最低测试层映射。从自然入口推演至可观察结果，核对端别、非目标、P0/P1 和环境可行性。
组件交互、effect 清理、异步回填、受控值与弹窗至少覆盖 component。缺任务或测试层列 BLOCKER。
逐项核对「Review Checklist（本次变更专用）」是否能判定是或否，覆盖错误、权限、状态、依赖方向和生成物。

| 级别 | 最少执行信息 |
|---|---|
| L1 | 一行给出精确定位、确定动作、可观察结果和验证入口 |
| L2 | 补充实现链路、DoD、局部验证，必要时展开非顺序依赖、签名变化及特殊风险 |
| L3 | 给出前置、步骤、任务特有约束、DoD、验证、停手条件及关联设计决策或反模式 |

允许继承分组契约、边界、前置和命令。多个 owner、独立调用链或独立验收结果要求拆分。
执行者仍需决定模型、错误语义、接口形态、落盘位置或跨端契约时列 BLOCKER。

## 报告与唯一结论

写入 `.orchestrator/design-review.md`。摘要列检查结论、四维契约位置、AS 覆盖、任务总数和级别分布。
仅展开不合格项，给出定位、证据、影响和修改建议。报告最后独占一行写以下唯一结论。

- `结论：REJECT` 用于根本冲突，停止当前方案。
- `结论：NEEDS_REVISION` 用于可修订问题。任一 BLOCKER、契约缺维度、现有符号无法定位、
  不可判定任务或 TBD、待确认、二选一、按实际情况、自行决定等占位都须退回修订。
- `结论：APPROVE` 仅在检查通过且无 BLOCKER 时使用。设计 Gate 留给 feature-design，trust 同样适用。
