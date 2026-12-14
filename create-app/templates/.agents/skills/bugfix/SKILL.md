---
name: bugfix
description: >
  在 Go/React 项目复现、诊断和修复已有行为缺陷，验证根因回归与最小修复。
  用于 $bugfix change-name、故障修复或跨 IDE 诊断交接。新能力或产品契约取舍交给 feature-design。
---

# 缺陷修复

主流程负责复现、根因和决策。先读 `AGENTS.md`、`docs/testing.md`、相关端约定和实际 diff。
证据统一放在 `openspec/changes/<change-name>/.orchestrator/`，按 Markdown 中的进度、决策和当前输入恢复。
不生成 feature 状态、交接 JSON 或虚构设计工件。仅请求诊断时交付诊断结论后停止。

## 1. 确定根因

| 文件 | 记录内容 |
|---|---|
| bug-report.md | 入口、现象、期望、环境、严重度、线索 |
| reproduction.md | 最小触发条件、稳定性、修复前实际结果、失败测试或可区分假设的运行证据 |
| diagnosis.md | 根因证据链、影响端与外部责任、最小修复、非目标、回归场景与最低层、风险 |

无法复现时列出缺少的日志、条件和下一项观测。只有猜测或证据冲突时留在诊断。
外部根因只处理本项目确有责任的错误语义、幂等、恢复或防御行为，不能宣称外部问题已修复。

## 2. 诊断确认与交接

`gate-diagnose` 展示上述证据、策略和边界。诊断与交付两个 Gate 均等待明确通过、修改或停止。
仅用户明确启用 trust 且硬条件满足时可记 `[信任通过]` 和理由。结论写入对应 Markdown。

通常在当前会话继续。P0/P1、高风险、长耗时或跨人、跨 IDE 时在诊断通过后写 `bugfix-handoff.md`。
引用三份材料和确认记录，列明受影响端、策略、Required、非目标和未决风险。接手方仍用 `$bugfix`，
核对文件、证据、边界与当前 diff。缺项或根因变化退回诊断，不直接进入实现。

## 3. 先回归再修复

按 [交付契约](../feature-exec/references/delivery-contract.md) 维护 `test-evidence.md`。用场景 ID 追溯根因与验收。
每个 P0/P1 根因至少安排一条 change-gate Required，跨层说明独有证明。

- 后端同包 unit 交 backend-implementer，前端 unit/component 交 frontend-implementer。先限定仅编辑测试。
- React effect、异步回填、受控表单、弹窗和保存再编辑至少覆盖 component。真实浏览器或系统旅程按需登记。
- App、API Smoke、Integration 交 test-writer。Writer 只改测试和必要 fixture/helper。
- 先跑出可解释的 Red，再改业务代码。只测表象、复制实现或无关编译失败均须修正。无法自动化记录替代验证、批准和风险。
- 实现按 DTO、错误语义和 API 依赖顺序分端完成。限定最小 diff，运行回归取得 Green，不顺带重构。

按 [调度约定](../feature-exec/references/subagent-dispatch.md) 读取当前客户端角色。以诊断材料替代 feature 设计输入，
传入 diff 基准、回归、边界和允许编辑范围。复杂后端修复按任务风险交给 `backend-implementer-complex`，前端由 `frontend-implementer` 直接实现。换角色仍须遵守失败处置与暂停条件。

## 4. 审查、测试和交付

- 按 [代码审查契约](../feature-exec/references/code-review-contract.md) 核对根因 → 修复 → 回归，使用诊断边界代替设计清单。
  检查只修表象、断言弱化、部分成功、回滚实际状态、并发、权限和历史兼容。修复后复审受影响范围。
- qa-tester 按实际依赖预检并跑全部 change-gate Required，记录命令、环境、分层计数与未执行项。
  未触发浏览器和系统测试保留 NOT_RUN 与风险，不自动阻断普通交付。
- 按交付契约区分 business、test_asset、environment 和 fixture。仅符合条件时允许一次局部自动修复。
  触发 gate-test-failure 时在 test-evidence 记录轮次、失败阶段、原因、已有证据、未跑项、方案、成本和暂停状态，
  同步已有交接。明确选择继续修复后才恢复目标阶段，暂缓、停止或泛称继续均保持暂停。不要调用 feature 状态命令。
- `gate-delivery` 要求最小修复、根因回归闭环、审查无阻断、change-gate Required 实跑大于零且全部通过。
  豁免须有已通过的替代验证、批准和风险记录。环境不足、全跳过或全豁免不能通过。

通过后仅在确有规格变化且已有相应 OpenSpec 变更时处理归档。汇报根因、修复、Red/Green、审查、实测范围和剩余风险。
