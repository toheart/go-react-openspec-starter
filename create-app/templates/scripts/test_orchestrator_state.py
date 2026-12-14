"""按交付契约验证门禁；所有状态与产物只写临时目录。"""
import importlib.util
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location(
    "orchestrator_state", Path(__file__).with_name("orchestrator-state.py")
)
state = importlib.util.module_from_spec(spec)
spec.loader.exec_module(state)


class GateTests(unittest.TestCase):
    def setUp(self):
        scratch = Path(os.environ.get("TEMP", tempfile.gettempdir())) / "dsh-scratch/ai-template-tests"
        scratch.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for name, value in {
            "REPO_ROOT": self.root,
            "CHANGES_DIR": self.root / "openspec/changes",
            "ARCHIVE_DIR": self.root / "openspec/changes/archive",
        }.items():
            replacement = patch.object(state, name, value)
            replacement.start()
            self.addCleanup(replacement.stop)
        self.change = state.change_dir("sample")
        self.change.mkdir(parents=True)
        output = patch.object(state, "print_json")
        output.start()
        self.addCleanup(output.stop)

    def run_command(self, *args):
        # 测试中的通过操作代表已获确认；单独用例验证缺少确认标记时拒绝。
        if args[0] == "set-gate" and args[4] == "passed":
            args = (*args, "--confirmed")
        parsed = state.build_parser().parse_args(args)
        parsed.handler(parsed)

    def write(self, name, content):
        path = self.change / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def ready_design(self):
        self.write("proposal.md", "## Why\n明确的需求\n")
        self.write("design.md", """## 影响端与验收契约
affected_ends:
  backend: true
  frontend: false
| 场景 ID | 验收行为（用户可观察） | 影响端 | 建议最低测试层 |
|---|---|---|---|
| AS-1 | 返回合法数据 | backend | unit |
## 实现反模式（SubAgent 必读）
1. 不绕过输入校验。
## Review Checklist（本次变更专用）
- [ ] 返回值符合接口契约？
## 错误响应契约（design-review 产出，implement 必读）
非法输入返回 400 INVALID_PARAMS。
""")
        self.write("tasks.md", "- [ ] 1.1 [L1] [后端] 修改目标字段；验证 go test\n")
        self.write(".orchestrator/design-review.md", "结论: APPROVE\n")
        data = state.base_state("design", "sample", False)
        for stage in ["explore", "propose", "design-review"]:
            data["stages"][stage] = "completed"
        state.save_state("design", "sample", data)

    def ready_execution(self):
        self.ready_design()
        self.run_command("set-gate", "design", "sample", "gate-design", "passed")
        self.run_command("write-handoff", "sample")
        data = state.base_state("execution", "sample", False)
        for stage in ["test-design", "implement", "code-review", "test-run"]:
            data["stages"][stage] = "completed"
        self.review = """| 维度 | 结论 | 证据或理由 |
|---|---|---|
| 业务正确性 | PASS | 提交校验 |
| 安全与权限 | N/A | 无权限变化 |
| 数据与并发一致性 | N/A | 无写入 |
| 性能与容量 | PASS | 固定查询 |
| 架构与可维护性 | PASS | 依赖方向已核对 |
| 测试有效性 | PASS | sample_test.go |

评审结论：可继续
"""
        self.write(".orchestrator/review-evidence.md", self.review)
        data["stages"]["experience-review"] = "skipped"
        data["experience_review_skip_reason"] = "仅内部实现"
        state.save_state("execution", "sample", data)
        for name in ["design.md", "tasks.md"]:
            path = self.change / name
            path.write_text(path.read_text(encoding="utf-8").replace("[ ]", "[x]"), encoding="utf-8")
        test_file = self.root / "backend/sample_test.go"
        test_file.parent.mkdir(parents=True, exist_ok=True)
        test_file.write_text("package sample\n", encoding="utf-8")
        self.evidence = """## 场景映射
| 场景 ID | 层级 | Required/Optional | 执行通道 | 独有证明 / 运行依赖 | 测试文件/任务 | 计划命令 | 状态 |
|---|---|---|---|---|---|---|---|
| AS-1 | unit | Required | change-gate | 输入校验；Go | backend/sample_test.go | go test | PASS |
## 分层结果
| 层级 | Required | Executed | PASS | FAIL | SKIP | NOT_RUN | 命令 | 环境 |
|---|---:|---:|---:|---:|---:|---:|---|---|
| Backend Unit | 1 | 1 | 1 | 0 | 0 | 0 | go test | local |
## Waiver 与遗留风险
| 场景 ID | 原因 | 替代验证 | 批准/确认 | 遗留风险 |
|---|---|---|---|---|
"""
        self.write(".orchestrator/test-evidence.md", self.evidence)

    def routing_evidence(self, rows):
        mapping = """## 场景映射
| 场景 ID | 层级 |
|---|---|
| AS-1 | unit |
| AS-2 | component |
## 逐场景分流
| 分流场景 | 路由 | 触发事实或反例 | 现有覆盖或缺口 | 独立审阅结论 |
|---|---|---|---|---|
"""
        self.write(".orchestrator/test-evidence.md", mapping + rows)

    def test_routing_requires_a_resolved_decision_for_every_scenario(self):
        self.ready_execution()
        self.run_command("set-stage", "execution", "sample", "test-design", "active")
        first = "| AS-1 | 直接 | 单入口校验 | 拟新增空标题用例 | — |\n"
        for invalid in [
            "",
            "| AS-2 | 返回设计 | 并发提交的优先级未定义 | 缺少契约 | — |",
            "| AS-2 | 独立审阅 | 撤回后提交 | 只覆盖列表 | — |",
            "| AS-2 | 复用 | 撤回后提交 | — | — |",
            "| AS-1 | 复用 | 单入口 | test_empty | — |",
        ]:
            with self.subTest(invalid=invalid):
                self.routing_evidence(first + invalid)
                with self.assertRaises(SystemExit):
                    self.run_command("set-stage", "execution", "sample", "test-design", "completed")
                self.assertEqual(state.load_json(state.state_path("execution", "sample"))["stages"]["test-design"], "active")
        self.routing_evidence(first + "| AS-2 | 独立审阅 | 撤回后提交 | 原测试只验证列表 | 采用 AS-2 的旧页面提交断言 |")
        self.run_command("set-stage", "execution", "sample", "test-design", "completed")
        self.assertEqual(state.load_json(state.state_path("execution", "sample"))["stages"]["test-design"], "completed")

    def delivery(self):
        self.run_command("set-gate", "execution", "sample", "gate-delivery", "passed")

    def test_delivery_rejects_pending_stages_even_in_trust_mode(self):
        self.ready_execution()
        data = state.base_state("execution", "sample", False)
        state.save_state("execution", "sample", data)
        self.run_command("init-execution", "sample", "--trust")
        with self.assertRaises(SystemExit):
            self.delivery()

    def test_non_trust_gate_requires_confirmation_marker(self):
        self.ready_execution()
        parsed = state.build_parser().parse_args(["set-gate", "execution", "sample", "gate-delivery", "passed"])
        with self.assertRaises(SystemExit):
            parsed.handler(parsed)

    def test_handoff_requires_passed_design_gate(self):
        self.ready_design()
        with self.assertRaises(SystemExit):
            self.run_command("write-handoff", "sample")

    def test_design_gate_rejects_empty_artifact(self):
        self.ready_design()
        self.write("design.md", "<!-- 未填写 -->")
        with self.assertRaises(SystemExit):
            self.run_command("set-gate", "design", "sample", "gate-design", "passed")

    def test_handoff_validation_rejects_emptied_artifact(self):
        self.ready_execution()
        self.write("proposal.md", "")
        with self.assertRaises(SystemExit):
            self.run_command("validate-handoff", "sample", "--allow-status", "execution_in_progress", "--check-artifacts")

    def test_valid_delivery_passes(self):
        self.ready_execution()
        self.delivery()
        self.assertEqual(state.load_json(state.state_path("execution", "sample"))["stages"]["gate-delivery"], "completed")

    def test_delivery_rejects_missing_evidence(self):
        self.ready_execution()
        (self.change / ".orchestrator/test-evidence.md").unlink()
        with self.assertRaises(SystemExit):
            self.delivery()

    def test_required_fail_skip_and_not_run_block_delivery(self):
        for result in ["FAIL", "SKIP", "NOT_RUN"]:
            with self.subTest(result=result):
                self.ready_execution()
                self.write(".orchestrator/test-evidence.md", self.evidence.replace("| PASS |", f"| {result} |"))
                with self.assertRaises(SystemExit):
                    self.delivery()

    def test_delivery_rejects_zero_required_tests(self):
        self.ready_execution()
        self.write(".orchestrator/test-evidence.md", self.evidence.replace("Required | change-gate", "Optional | change-gate").replace("| 1 | 1 | 1 |", "| 0 | 1 | 1 |"))
        with self.assertRaises(SystemExit):
            self.delivery()

    def test_delivery_rejects_inconsistent_counts(self):
        self.ready_execution()
        self.write(".orchestrator/test-evidence.md", self.evidence.replace("| 1 | 1 | 1 |", "| 1 | 0 | 1 |"))
        with self.assertRaises(SystemExit):
            self.delivery()

    def test_delivery_rejects_unmapped_acceptance_scenario(self):
        self.ready_execution()
        self.write(".orchestrator/test-evidence.md", self.evidence.replace("AS-1", "AS-2"))
        with self.assertRaises(SystemExit):
            self.delivery()

    def test_delivery_requires_completed_tasks_and_review_checklist(self):
        for name in ["tasks.md", "design.md"]:
            with self.subTest(name=name):
                self.ready_execution()
                path = self.change / name
                self.write(name, path.read_text(encoding="utf-8").replace("[x]", "[ ]"))
                with self.assertRaises(SystemExit):
                    self.delivery()

    def test_on_demand_not_run_does_not_block_delivery(self):
        self.ready_execution()
        evidence = self.evidence.replace("## 分层结果", "| AS-1 | e2e | Required | on-demand-system | 真实链路 | frontend/e2e/system/sample.spec.ts | npm run test:e2e | NOT_RUN |\n## 分层结果")
        evidence = evidence.replace("## Waiver", "| System E2E | 1 | 0 | 0 | 0 | 0 | 1 | npm run test:e2e | dev |\n## Waiver")
        self.write(".orchestrator/test-evidence.md", evidence)
        self.delivery()

    def test_set_stage_cannot_bypass_gate(self):
        self.ready_execution()
        with self.assertRaises(SystemExit):
            self.run_command("set-stage", "execution", "sample", "gate-delivery", "completed")

    def test_archive_cannot_start_before_delivery(self):
        self.ready_execution()
        with self.assertRaises(SystemExit):
            self.run_command("set-stage", "execution", "sample", "archive", "active")

    def test_upstream_retry_invalidates_gate_and_handoff(self):
        self.ready_execution()
        self.run_command("set-stage", "design", "sample", "propose", "active")
        handoff = state.load_json(state.handoff_path("sample"))
        self.assertEqual(handoff["status"], "needs_design_revision")
        self.assertFalse(handoff["design_gate_passed"])

    def test_counts_cannot_claim_pass_for_a_different_layer(self):
        self.ready_execution()
        self.write(".orchestrator/test-evidence.md", self.evidence.replace("Backend Unit", "Frontend Component"))
        with self.assertRaises(SystemExit):
            self.delivery()

    def test_trust_cannot_bypass_required_failure(self):
        self.ready_execution()
        data = state.load_json(state.state_path("execution", "sample"))
        data["trust"] = True
        state.save_state("execution", "sample", data)
        self.write(".orchestrator/test-evidence.md", self.evidence.replace("| PASS |", "| FAIL |"))
        with self.assertRaises(SystemExit):
            self.delivery()

    def test_paused_failure_requires_explicit_resume(self):
        self.ready_execution()
        self.run_command("set-stage", "execution", "sample", "test-run", "failed", "--overall-status", "paused", "--failure-class", "business", "--reason", "Input validation failed")
        with self.assertRaises(SystemExit):
            self.run_command("set-stage", "execution", "sample", "implement", "active", "--trust")
        self.run_command("set-stage", "execution", "sample", "implement", "active", "--resume-confirmed", "--reason", "User approved local fix")
        data = state.load_json(state.state_path("execution", "sample"))
        self.assertFalse(data["requires_confirmation"])
        self.assertEqual(data["stages"]["test-run"], "pending")
        self.assertEqual(data["resume_decision"]["reason"], "User approved local fix")

    def test_overall_completed_cannot_bypass_pending_stages(self):
        self.ready_execution()
        with self.assertRaises(SystemExit):
            self.run_command("set-stage", "execution", "sample", "implement", "completed", "--overall-status", "completed")

    def test_waiver_requires_passed_substitute_verification(self):
        self.ready_execution()
        design = (self.change / "design.md").read_text(encoding="utf-8")
        self.write("design.md", design.replace("## 实现反模式", "| AS-2 | 展示权限提示 | frontend | component |\n## 实现反模式"))
        evidence = self.evidence.replace("## 分层结果", "| AS-2 | component | Optional | change-gate | 权限提示 | manual | manual | NOT_RUN |\n## 分层结果")
        evidence = evidence.replace("## Waiver", "| Frontend Component | 0 | 0 | 0 | 0 | 0 | 1 | manual | local |\n## Waiver")
        evidence = evidence.replace("| 替代验证 | 批准/确认 |", "| 替代验证 | 替代验证结果 | 批准/确认 |").replace("|---|---|---|---|---|\n", "|---|---|---|---|---|---|\n")
        evidence += "| AS-2 | 外部依赖不可用 | 人工验证权限提示 | NOT_RUN | 用户批准 | 未覆盖自动回归 |\n"
        self.write(".orchestrator/test-evidence.md", evidence)
        with self.assertRaises(SystemExit):
            self.delivery()
        self.write(".orchestrator/test-evidence.md", evidence.replace("人工验证权限提示 | NOT_RUN", "人工验证权限提示 | PASS"))
        self.delivery()

    def test_p2_optional_case_can_remain_not_run(self):
        self.ready_execution()
        design = (self.change / "design.md").read_text(encoding="utf-8")
        design = design.replace("| 场景 ID |", "| 场景 ID | 优先级 |").replace("|---|---|---|---|", "|---|---|---|---|---|").replace("| AS-1 |", "| AS-1 | P1 |")
        self.write("design.md", design.replace("## 实现反模式", "| AS-2 | P2 | 次要提示 | frontend | component |\n## 实现反模式"))
        evidence = self.evidence.replace("## 分层结果", "| AS-2 | component | Optional | change-gate | 次要提示 | manual | manual | NOT_RUN |\n## 分层结果")
        evidence = evidence.replace("## Waiver", "| Frontend Component | 0 | 0 | 0 | 0 | 0 | 1 | manual | local |\n## Waiver")
        self.write(".orchestrator/test-evidence.md", evidence)
        self.delivery()

    def test_named_structure_check_rejects_gate_before_predecessors(self):
        data = state.base_state("execution", "sample", False)
        data["stages"]["gate-delivery"] = "completed"
        state.save_state("execution", "sample", data)
        with self.assertRaises(SystemExit):
            self.run_command("validate-structure", "sample")

    def test_execution_cannot_start_without_handoff(self):
        self.ready_design()
        self.run_command("set-gate", "design", "sample", "gate-design", "passed")
        with self.assertRaises(SystemExit):
            self.run_command("init-execution", "sample")

    def test_execution_does_not_override_design_revision(self):
        self.ready_execution()
        self.run_command("set-stage", "design", "sample", "propose", "active")
        with self.assertRaises(SystemExit):
            self.run_command("init-execution", "sample")
        self.assertEqual(state.load_json(state.handoff_path("sample"))["status"], "needs_design_revision")

    def test_completed_archive_keeps_state_in_archived_directory(self):
        self.ready_execution()
        self.delivery()
        self.run_command("set-stage", "execution", "sample", "archive", "active")
        archived = state.ARCHIVE_DIR / "2026-10-09-sample"
        archived.parent.mkdir(parents=True)
        self.change.rename(archived)
        self.run_command("set-stage", "execution", "sample", "archive", "completed")
        self.assertFalse(self.change.exists())
        self.assertEqual(state.load_json(archived / ".orchestrator/handoff.json")["status"], "completed")

    def execution(self):
        return state.load_json(state.state_path("execution", "sample"))

    def stage(self, name, status, *extra):
        self.run_command("set-stage", "execution", "sample", name, status, *extra)

    def reapprove(self):
        self.run_command("set-stage", "design", "sample", "propose", "active")
        with self.assertRaises(SystemExit):
            self.delivery()
        for name in ("propose", "design-review"):
            self.run_command("set-stage", "design", "sample", name, "completed")
        self.run_command("set-gate", "design", "sample", "gate-design", "passed")
        self.run_command("write-handoff", "sample")

    def pause(self):
        self.stage("test-run", "failed", "--overall-status", "paused",
                   "--failure-class", "business", "--reason", "重复失败")

    def test_force_and_trust_do_not_reset_pause(self):
        self.ready_execution()
        self.pause()
        with self.assertRaises(SystemExit):
            self.run_command("init-execution", "sample", "--force")
        self.run_command("init-execution", "sample", "--trust")
        with self.assertRaises(SystemExit):
            self.stage("implement", "active", "--resume-confirmed", "--reason", "  ")
        with self.assertRaises(SystemExit):
            self.run_command("set-gate", "execution", "sample", "gate-delivery", "failed")
        self.assertEqual(self.execution()["status"], "paused")
        self.assertTrue(self.execution()["requires_confirmation"])

    def test_reapproval_drops_delivery_and_blocks_direct_reuse(self):
        self.ready_execution()
        self.delivery()
        self.reapprove()
        with self.assertRaises(SystemExit):
            self.stage("archive", "active")
        self.run_command("init-execution", "sample")
        data = self.execution()
        self.assertEqual(data["current_stage"], "test-design")
        self.assertEqual(set(data["stages"].values()), {"pending"})
        self.assertFalse(data.get("gate_decisions"))
        with self.assertRaises(SystemExit):
            self.delivery()

    def test_reapproval_keeps_pause_and_failure_history(self):
        self.ready_execution()
        self.pause()
        self.reapprove()
        self.run_command("init-execution", "sample")
        self.assertEqual(self.execution()["status"], "paused")
        with self.assertRaises(SystemExit):
            self.stage("test-design", "active")
        self.stage("test-design", "active", "--resume-confirmed", "--reason", "确认重新验证")
        self.assertEqual(self.execution()["last_failure"]["class"], "business")
        self.assertEqual(self.execution()["status"], "active")

    def test_experience_rework_needs_evidence_or_reason(self):
        self.ready_execution()
        self.delivery()
        self.stage("implement", "active")
        self.assertFalse(self.execution().get("gate_decisions"))
        self.assertNotIn("experience_review_skip_reason", self.execution())
        self.stage("implement", "completed")
        self.assertEqual(self.execution()["current_stage"], "experience-review")
        with self.assertRaises(SystemExit):
            self.stage("code-review", "active")
        with self.assertRaises(SystemExit):
            self.stage("experience-review", "skipped")
        self.stage("experience-review", "active")
        self.write(".orchestrator/experience-review.md", "评审结论：受阻")
        with self.assertRaises(SystemExit):
            self.stage("experience-review", "completed")
        self.write(".orchestrator/experience-review.md", "开发版本 1 已复验保存。\n评审结论：通过")
        self.stage("experience-review", "completed")
        self.stage("code-review", "active")
        self.stage("experience-review", "skipped", "--reason", "已撤销页面变更")
        self.assertEqual(self.execution()["experience_review_skip_reason"], "已撤销页面变更")
        self.stage("code-review", "active")

    def test_review_evidence_rechecked_at_gate_and_archive(self):
        self.ready_execution()
        for review in ["", self.review.replace("性能与容量", "其他"),
                       self.review.replace("固定查询", "待补"), self.review.replace("PASS", "BLOCKED"),
                       self.review.replace("可继续", "阻断")]:
            with self.subTest(report=review), self.assertRaises(SystemExit):
                self.write(".orchestrator/review-evidence.md", review)
                self.delivery()
        self.write(".orchestrator/review-evidence.md", self.review)
        self.delivery()
        self.write(".orchestrator/review-evidence.md", self.review.replace("PASS", "待补证据"))
        with self.assertRaises(SystemExit):
            self.stage("archive", "active")

    def test_old_execution_migrates_without_losing_pause(self):
        self.ready_execution()
        self.pause()
        data = self.execution()
        data["stages"].pop("experience-review", None)
        data.pop("experience_review_skip_reason", None)
        state.atomic_write_json(state.state_path("execution", "sample"), data)
        self.run_command("init-execution", "sample")
        data = self.execution()
        self.assertEqual(data["status"], "paused")
        self.assertEqual(data["current_stage"], "test-run")
        self.assertEqual(data["stages"]["experience-review"], "skipped")
        self.assertTrue(data["experience_review_skip_reason"])

    def test_archiving_requires_a_passing_decision_not_only_stage(self):
        self.ready_execution()
        self.delivery()
        data = self.execution()
        data["gate_decisions"] = []
        state.atomic_write_json(state.state_path("execution", "sample"), data)
        with self.assertRaises(SystemExit):
            self.stage("archive", "active")

    def test_design_review_requires_unambiguous_approval(self):
        self.ready_design()
        for decision in ["NEEDS_REVISION", "REJECT", "APPROVE / NEEDS_REVISION / REJECT"]:
            self.write(".orchestrator/design-review.md", "结论: " + decision)
            with self.subTest(decision=decision), self.assertRaises(SystemExit):
                self.run_command("set-gate", "design", "sample", "gate-design", "passed", "--trust")

    def test_visible_change_from_initialization_to_archive(self):
        self.ready_execution()
        # 仅复用示例工件与实际测试文件，从空状态经命令逐步完成两条流水线。
        self.run_command("init-design", "sample", "--force")
        for name in ("explore", "propose", "design-review"):
            self.run_command("set-stage", "design", "sample", name, "active")
            self.run_command("set-stage", "design", "sample", name, "completed")
        self.run_command("set-gate", "design", "sample", "gate-design", "passed")
        self.run_command("write-handoff", "sample")
        self.run_command("validate-handoff", "sample", "--check-artifacts")
        self.run_command("init-execution", "sample")
        self.write(".orchestrator/test-evidence.md", self.evidence.replace(
            "## 分层结果",
            "## 逐场景分流\n| 分流场景 | 路由 | 触发事实或反例 | 现有覆盖或缺口 | 独立审阅结论 |\n"
            "|---|---|---|---|---|\n| AS-1 | 直接 | 单入口 | 新增提交验证 | — |\n## 分层结果"
        ))
        self.write(".orchestrator/experience-review.md", "开发入口实测已复验。\n评审结论：通过")
        for name in ("test-design", "implement", "experience-review", "code-review", "test-run"):
            self.stage(name, "active")
            self.stage(name, "completed")
        self.delivery()
        self.run_command("validate-structure", "sample")
        self.write(".orchestrator/experience-review.md", "评审结论：受阻")
        with self.assertRaises(SystemExit):
            self.stage("archive", "active")
        self.write(".orchestrator/experience-review.md", "开发入口实测已复验。\n评审结论：通过")
        self.stage("archive", "active")
        state.ARCHIVE_DIR.mkdir()
        self.change.rename(state.ARCHIVE_DIR / "2026-12-14-sample")
        self.stage("archive", "completed")
        self.assertEqual(self.execution()["status"], "completed")
        with self.assertRaises(SystemExit):
            self.run_command("init-execution", "sample")

    def test_old_execution_before_code_review_still_requires_trial(self):
        self.ready_execution()
        data = self.execution()
        data["stages"].pop("experience-review")
        data.pop("experience_review_skip_reason")
        data["stages"].update({"code-review": "pending", "test-run": "pending"})
        state.atomic_write_json(state.state_path("execution", "sample"), data)
        self.run_command("init-execution", "sample")
        self.assertEqual(self.execution()["current_stage"], "experience-review")
        with self.assertRaises(SystemExit):
            self.stage("code-review", "active")

    def test_draft_invalidates_prior_approval(self):
        self.ready_design()
        self.run_command("set-gate", "design", "sample", "gate-design", "passed")
        self.run_command("write-handoff", "sample")
        self.run_command("write-handoff", "sample", "--status", "draft")
        self.assertFalse(state.load_json(state.handoff_path("sample"))["design_gate_passed"])
        with self.assertRaises(SystemExit):
            self.run_command("write-handoff", "sample")
        with self.assertRaises(SystemExit):
            self.run_command("init-execution", "sample")


if __name__ == "__main__":
    unittest.main()
