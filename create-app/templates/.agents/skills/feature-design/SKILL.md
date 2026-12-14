---
name: feature-design
description: >
  在 Go/React OpenSpec 项目中把需求推进到可执行、可验收的设计：调研代码、生成
  OpenSpec proposal/design/tasks、做架构级 design-review，产出 handoff 交接给执行阶段。
  用于用户请求 `$feature-design change-name`、启动或恢复 feature 设计阶段、
  需要把模糊需求收敛为可执行设计时。
---

# Feature 设计

在仓库根完成 explore → propose → design-review → gate-design → write-handoff。
只裁定验收行为、影响端和建议最低测试层，不写实现、测试代码或详细 test-guides。

## 启动与恢复

读 `AGENTS.md`、`docs/README.md`、`docs/quickstart.md`、`docs/testing.md` 和
`openspec/docs/orchestrator-state-convention.md`。工件在 `openspec/changes/<change-name>/`。
新 change 用根配置 `spec-driven-custom`。用 `openspec status --change <change-name> --json`
核对 schemaName，已有 change 保留自身 Schema，不批量迁移。

```bash
python scripts/orchestrator-state.py init-design <change-name> [--trust]
python scripts/orchestrator-state.py set-stage design <change-name> <stage> <active|completed|failed|skipped>
```

用户明确指定信任模式才加 `--trust`。只用脚本维护 `.orchestrator/design-state.json`。
从首个未完成阶段继续，开始标 active，完成标 completed。已有有效交接则不重复设计。
要改已交接设计时重新激活受影响阶段，原交接随之失效。

## 1. explore

新功能、跨端或边界不清时读 [探索约定](references/openspec-explore.md)。仅小且明确的变更可以 skipped。
沿真实入口和调用链核实事实。跨域、可并行问题或关键假设需独立查证时委派 explorer，
调度前读 [调度约定](references/subagent-dispatch.md) 和对应的
[Codex](references/runtime-codex.md)、[Claude Code](references/runtime-claude-code.md) 或 [Cursor](references/runtime-cursor.md) 规则。

将文件、符号、结论和未核实假设写入 `.orchestrator/explore-report.md`。
形成 2～3 个正常场景，并覆盖输入异常、状态冲突、依赖失败和权限边界。

## 2. propose

按 [提案约定](references/openspec-propose.md) 和当前 Schema 生成 proposal.md、design.md、tasks.md 与适用的 specs。
在 design 的「影响端与验收契约」固化影响端和矩阵，保留规定列名。

```yaml
affected_ends:
  backend: true|false
  frontend: true|false
  external_systems: []
```

| 场景 ID | 优先级 | 验收行为（用户可观察） | 影响端 | 建议最低测试层 |
|---|---|---|---|---|
| AS-1 | P1 | 管理员从列表编辑名称，保存并重新打开后仍显示新名称 | frontend/backend | component |

- 从角色日常入口写目标和结果，避免规定点击步骤。后台写触发与业务结果。P0/P1 不能自动化时注明人工或灰度验证及原因。
- React 组件交互、effect 依赖与清理、异步回填、受控值、Modal/Portal 和保存再编辑最低包含 component。
  真实布局或跨页面系统旅程再考虑 browser-ui 或 e2e。
- 分页、批量、循环外调、轮询、重试、大数据渲染写明增长因素、规模依据或缺口、有效上限与验证办法。
  调用计数可验证请求量，时延承诺需在现有开发资源实测。
- 写清非目标入口隐藏或禁用策略、「实现反模式（SubAgent 必读）」和可逐项判定的「Review Checklist（本次变更专用）」。

tasks 按 `[共享]`、`[后端]`、`[前端]`、`[联调]` 依赖排序，仅保留实际分组。
每项单一 owner、单次会话可交付，标明级别、端、文件或符号、动作、AS、完成态与局部验证命令。
按评审要求拆分 L1～L3，禁止占位。影响验收的取舍必须在设计时解决。

## 3. design-review 与 gate-design

主流程亲自执行 [方案评审](../design-review/SKILL.md)，读 `.orchestrator/design-review.md` 最终结论。

| 结论 | 后续动作 |
|---|---|
| NEEDS_REVISION | 标评审 failed，重新激活 propose，修改并重审，即使没有 BLOCKER |
| REJECT | 标评审 failed，说明根本冲突并停止 |
| APPROVE 且无 BLOCKER | 标评审 completed，按 [Gate 模板](references/gate-templates.md) 展示摘要 |

检查契约、验收、任务路由、验证可行性和非目标入口。普通模式停下等待明确通过、修改或停止。
仅已确认通过时加 `--confirmed`。trust 同样须满足所有条件，记录 `[信任通过]` 和理由，不模拟用户确认。
修改或停止记 failed，修改时回到对应设计阶段。

```bash
python scripts/orchestrator-state.py set-gate design <change-name> gate-design <passed|failed> [--confirmed] --reason "<依据>"
```

## 4. write-handoff

仅通过后执行。默认必需文件仅 proposal、design、tasks。报告存在时加 `--optional .orchestrator/explore-report.md`。
逐条用 `--pending-risk` 记录风险，不交接 test-plan 或 test-guides。

```bash
python scripts/orchestrator-state.py write-handoff <change-name> --executor-note "归档前完成测试设计、Required 及交付 Gate" --gate-decision "<依据>"
python scripts/orchestrator-state.py validate-handoff <change-name> --check-artifacts
```

输出 change、目录、设计评审、状态、handoff、关键决策和风险。下一步为 `$feature-exec <change-name>`。
