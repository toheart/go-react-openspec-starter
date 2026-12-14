# Runtime: Codex

## 官方启动方式

Codex 官方文档明确说明：

- Codex 只有在你「显式要求」时才会 spawn subagent
- 内置 agent 有 `default`、`worker`、`explorer`
- 自定义 agent 定义文件位置是 `.codex/agents/*.toml` 或 `~/.codex/agents/*.toml`
- 可用 `/agent` 查看和切换活动 agent 线程

官方示例句式：

```text
Review this branch against main. Have pr_explorer map the affected code paths, reviewer find real risks, and docs_researcher verify the framework APIs that the patch relies on.
```

## 重要区分

- `.agents/skills/` 是 Skill 源目录，Codex 直接读取
- `.codex/agents/` 才是 Codex 的自定义 subagent 目录

不能把 `.claude/agents/*.md` 直接当 Codex subagent 用。`.codex/agents/` 与 `.claude/agents/` 由各自 IDE 原生维护，不在 `scripts/sync-ide-skills.*` 的同步范围内；两边清单需要对等，新增角色时两个目录都要补。

## 执行阶段调度

- 主流程负责需求决策、跨端契约和最终验收。局部问题可以直接查证，独立评审与必要的并行任务按[调度约定](subagent-dispatch.md)委派。
- 默认用独立上下文（`fork_turns="none"`），只传任务所需约束、输入路径、文件边界和已有证据。只有必须依赖完整对话且摘要不足时才继承历史。输入未变的检查复用已有结果。
- 以 `.codex/agents/<角色>.toml` 的模型和推理强度为准。优先绑定已加载的原生角色。客户端尚未列出目标角色时，使用新上下文的通用角色，按对应文件显式指定模型和推理强度，并要求先读该文件的 `developer_instructions`。无法匹配时说明差异，避免静默继承主模型。
- 普通后端用 `backend-implementer`，复杂后端用 `backend-implementer-complex`。React 编码由 `frontend-implementer` 直接完成。独立体验评审用 `experience-reviewer`，始终使用新上下文，首轮只给指引和任务卡。
- 其他工作按阶段分配给 `explorer`、`qa-test-planner`、`test-writer`、`qa-tester` 和对应的审查角色。按原有流程将结果写回 OpenSpec 与 `.orchestrator`。

## Prompt 约束

- 说明当前阶段
- 说明输入工件
- 说明输出文件
- 只在实现和测试写作阶段允许改代码
