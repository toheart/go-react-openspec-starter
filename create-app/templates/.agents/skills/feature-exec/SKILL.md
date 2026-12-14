---
name: feature-exec
description: >
  消费 feature-design 产出的 handoff 与 OpenSpec 工件，完成测试设计、实现与同层测试、
  独立体验评审、代码审查、Required 测试执行、统一交付 Gate 与归档。
  用于用户请求 `$feature-exec change-name`、启动或恢复 feature 交付、从 handoff.json 落地已完成的变更时。
---

# Feature 执行

主流程负责路由、证据、状态和交付决策。所有 CLI 在仓库根执行。
读 `AGENTS.md`、`docs/README.md`、`docs/testing.md`、`openspec/docs/orchestrator-state-convention.md`
与 `openspec/docs/test-guides-convention.md`。开始前检查工作区和未跟踪文件，隔离无关改动。

## 检查交接与恢复

1. 确定 change-name，读取 `openspec/changes/<change-name>/.orchestrator/` 的 handoff 和 execution-state。
   首次必须 design_ready，恢复可 execution_in_progress。completed 不重复推进，缺件、draft 或 needs_design_revision 返回设计。
2. 读 proposal、design、tasks 和当前 diff。先验证，后初始化。用户明确指定 trust 时才加 `--trust`。
3. 先查 paused 或 requires_confirmation，命中时转失败处置。否则从首个未完成阶段继续。
   重新交接时先校验并初始化，旧暂停仍生效。取得明确确认后激活 test-design，不得从旧交付阶段继续。旧状态按需迁移，不批量重写。阶段先 active，证据齐备才 completed。

```bash
python scripts/orchestrator-state.py validate-handoff <change-name> --allow-status design_ready --allow-status execution_in_progress --check-artifacts
python scripts/orchestrator-state.py init-execution <change-name> [--trust]
python scripts/orchestrator-state.py set-stage execution <change-name> <stage> <active|completed|failed>
```

只用脚本写状态。恢复时优先读已有证据、变更输入和当前阶段指引。
调度前读 [调度约定](references/subagent-dispatch.md) 及对应的
[Codex](references/runtime-codex.md)、[Claude Code](references/runtime-claude-code.md) 或 [Cursor](references/runtime-cursor.md) 约定。
同阶段独立任务可并行，传变更基准、场景、职责、可编辑范围、Required、非目标和报告位置。

## 1. test-design

按 [测试设计](../test-design/SKILL.md) 与 [交付契约](references/delivery-contract.md) 逐场景分流。
主流程决定最低有效层、Required/Optional、执行通道及独有证明，风险缺覆盖时委派 qa-test-planner 只读反例审阅。
预期不清退回设计，禁止从实现反推断言。只创建必要的 test-guides 和 `.orchestrator/test-evidence.md`。
完成时脚本校验映射、分流和审阅依据。此处不增加人工 Gate。

## 2. implement

读 [实现约定](references/openspec-apply-change.md)、已有 explore-report、设计反模式、错误契约、相关 test-guides。
按 affected_ends 和 tasks 分端调度。两端都无可执行任务时停止并说明。每项绑定 AS 与 Required。

| 任务 | 角色与交付 |
|---|---|
| Go 后端与同包 unit | 默认 `backend-implementer`，复杂实现按[调度约定](references/subagent-dispatch.md)交给 `backend-implementer-complex`，domain/application 优先 Red → 最小实现 → Green |
| React 与 unit/component | `frontend-implementer` 直接实现，自定义 hook 优先 Red，组件稳定行为契约后验证交互 |
| App、API Smoke、Integration | test-writer，接口稳定后补齐，仅改测试与必要 fixture/helper |

Implementer 回报实现、测试文件、命令与 Red/Green 或替代证据。汇合全部变更并逐项勾选已完成任务。
禁止删用例、弱化断言、扩展非目标。按需 Browser UI / System E2E 先登记资产、触发条件、运行计划和风险。

## 3. experience-review

按 [体验评审](references/experience-review.md) 判断用户可见影响，后端改变反馈也算。
独立试用后再提供判据。报告写 `.orchestrator/experience-review.md`，通过时末行写「评审结论：通过」。
仅无可见影响时使用以下命令。环境阻塞不得跳过。

```bash
python scripts/orchestrator-state.py set-stage execution <change-name> experience-review skipped --reason "<具体依据>"
```

## 4. code-review

按 [代码审查契约](references/code-review-contract.md) 审查实际 diff。基础审查按端，专项按风险。
主流程核对 AS → 实现 → 测试，并依据证据逐项勾选 design 的 Review Checklist。
将六维结论和专项结果汇总到 `.orchestrator/review-evidence.md`。缺证据或仍有阻断不能继续。
相关输入变化时复审、补测并更新证据。审核退回已完成阶段时先执行失败处置。

## 5. test-run

qa-tester 按 test-guides 和映射执行全部 change-gate Required，分层回填实际命令、环境、基准和计数。
后端跑受影响包 `go test`，前端在 frontend 跑 `npm test -- <files>`。
集成与验收按依赖预检 `python scripts/check-test-env.py integration` 或 `qa`。
仅用户、验收范围或流水线触发时走 [系统 E2E](../system-e2e/SKILL.md)。未触发通道保留 NOT_RUN 和风险。

## 失败处置

按交付契约分为 business、test_asset、environment、fixture。仅单根因、局部、不改共享设施、预计 ≤10 分钟时
同轮可自动修复一次，随后复审重跑。第二次失败、多个业务问题、审查退回、边界变化、共享设施变更、
缺少授权或 fixture 等命中条件时立即暂停。gate-test-failure 是条件确认，不能作为阶段写入。

```bash
python scripts/orchestrator-state.py set-stage execution <change-name> <失败阶段> failed --overall-status paused --failure-class <分类> --reason "<证据>"
```

按 [Gate 模板](references/gate-templates.md) 展示轮次、分类、证据、未跑项、方案和成本。
暂缓、停止或未明确处置时保持暂停。trust 不豁免。明确确认继续修复后才执行以下命令，清除下游状态和旧决策。

```bash
python scripts/orchestrator-state.py set-stage execution <change-name> <目标阶段> active --resume-confirmed --reason "<确认的修复范围>"
```

## 6. gate-delivery 与 archive

核对任务与清单完成、体验有证据或理由、六维及必要专项针对当前 diff 已闭环、P0/P1 全覆盖。
change-gate Required 实跑大于零且无 FAIL/SKIP/NOT_RUN。豁免须有通过的替代验证、批准与风险记录。
Optional SKIP 和未触发的按需通道列入风险，不单独阻断。

普通模式展示摘要并停下等待通过、修改或停止。只有用户明确通过才带 `--confirmed`。
trust 也必须满足硬条件，输出 `[信任通过]` 及依据。修改或停止记 failed。

```bash
python scripts/orchestrator-state.py set-gate execution <change-name> gate-delivery <passed|failed> [--confirmed] --reason "<依据>"
```

仅 passed 后激活 archive，读 [归档约定](references/openspec-archive-change.md)，执行 `openspec archive <change-name> --yes`。
成功后标 completed，按 [完成模板](references/completion-template.md) 输出结果、证据和风险。
