#!/usr/bin/env python3
"""Feature 编排共享状态脚本。

设计阶段（feature-design）与执行阶段（feature-exec）通过本脚本维护
`openspec/changes/<change-name>/.orchestrator/` 下的状态与交接文件。
状态只允许由本脚本写入，不手写 JSON。
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
CHANGES_DIR = REPO_ROOT / "openspec" / "changes"
ARCHIVE_DIR = CHANGES_DIR / "archive"
ARCHIVE_PREFIX_RE = re.compile(r"^\d{4}-\d{2}-\d{2}-")
ARCHIVE_PREFIX_LEN = 11
_ARCHIVE_NOTE_EMITTED: set[str] = set()

DESIGN_STAGES = [
    "explore",
    "propose",
    "design-review",
    "gate-design",
    "write-handoff",
]

EXECUTION_STAGES = [
    "test-design",
    "implement",
    "code-review",
    "test-run",
    "gate-delivery",
    "archive",
]

ROLE_CONFIG = {
    "design": {
        "owner_ide": "cursor",
        "file_name": "design-state.json",
        "stages": DESIGN_STAGES,
        "skill_name": "feature-design",
    },
    "execution": {
        "owner_ide": "claude-code",
        "file_name": "execution-state.json",
        "stages": EXECUTION_STAGES,
        "skill_name": "feature-exec",
    },
}

STAGE_STATUSES = {"pending", "active", "completed", "failed", "skipped"}
GATE_RESULTS = {"passed", "failed", "skipped"}
FAILURE_CLASSES = {"business", "test_asset", "environment", "fixture"}

# 设计阶段不得包含的产物阶段：需求摘要与测试设计分别由 proposal/design/tasks
# 和执行侧 test-design 承担，重复登记会让状态机出现两个事实来源。
FORBIDDEN_DESIGN_STAGES = {"brief", "test-design"}
REQUIRED_HANDOFF_ARTIFACTS = {"proposal.md", "design.md", "tasks.md"}
FORBIDDEN_HANDOFF_OPTIONAL_ARTIFACTS = {".orchestrator/brief.md"}

CURRENT_SCHEMA_VERSION = 2


def now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def fail(message: str) -> None:
    print(message, file=sys.stderr)
    raise SystemExit(1)


def change_dir(change_name: str) -> Path:
    """定位 change 目录：优先活跃目录，其次已归档的 `<YYYY-MM-DD>-<name>`。

    `openspec archive` 会把 `openspec/changes/<name>/` 整体移到
    `openspec/changes/archive/<YYYY-MM-DD>-<name>/`。若此处只认活跃目录，
    归档后再跑 `set-stage` 会重建一个空的活跃目录：
    写进去的状态文件没有历史（阶段全 pending），而归档目录中的真实历史被忽略；
    读取类命令（`validate-structure`）也会因文件不存在而静默通过。
    """
    active = CHANGES_DIR / change_name
    if active.exists():
        return active
    if ARCHIVE_DIR.is_dir():
        # 逐个目录精确比对后缀，避免把 change_name 当 glob 模式解释。
        matches = sorted(
            entry
            for entry in ARCHIVE_DIR.iterdir()
            if entry.is_dir()
            and ARCHIVE_PREFIX_RE.match(entry.name)
            and entry.name[ARCHIVE_PREFIX_LEN:] == change_name
        )
        if matches:
            resolved = matches[-1]
            if change_name not in _ARCHIVE_NOTE_EMITTED:
                _ARCHIVE_NOTE_EMITTED.add(change_name)
                print(f"note: '{change_name}' is archived; using {resolved}", file=sys.stderr)
            return resolved
    return active


def orchestrator_dir(change_name: str) -> Path:
    return change_dir(change_name) / ".orchestrator"


def state_path(role: str, change_name: str) -> Path:
    return orchestrator_dir(change_name) / ROLE_CONFIG[role]["file_name"]


def handoff_path(change_name: str) -> Path:
    return orchestrator_dir(change_name) / "handoff.json"


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(path.suffix + ".tmp")
    temp_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temp_path.replace(path)


def load_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        fail(f"missing file: {path}")
    except json.JSONDecodeError as exc:
        fail(f"invalid json in {path}: {exc}")


def print_json(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def ensure_role(role: str) -> None:
    if role not in ROLE_CONFIG:
        fail(f"unsupported role: {role}")


def ensure_stage(role: str, stage: str) -> None:
    if stage not in ROLE_CONFIG[role]["stages"]:
        fail(f"unknown stage for role '{role}': {stage}")


def base_state(role: str, change_name: str, trust: bool) -> dict[str, Any]:
    return {
        "schema_version": CURRENT_SCHEMA_VERSION,
        "change_name": change_name,
        "role": role,
        "owner_ide": ROLE_CONFIG[role]["owner_ide"],
        "skill": ROLE_CONFIG[role]["skill_name"],
        "trust": trust,
        "status": "active",
        "current_stage": "",
        "stages": {stage: "pending" for stage in ROLE_CONFIG[role]["stages"]},
        "updated_at": now_iso(),
    }


def normalize_active_stage(data: dict[str, Any]) -> bool:
    """保证状态中最多只有一个 active，并以 current_stage 为权威。"""
    stages = data.get("stages", {})
    active_stages = [name for name, status in stages.items() if status == "active"]
    if len(active_stages) <= 1:
        return False

    current_stage = data.get("current_stage", "")
    keep = current_stage if current_stage in active_stages else active_stages[0]
    for stage in active_stages:
        if stage != keep:
            stages[stage] = "pending"
    data["current_stage"] = keep
    return True


def migrate_state(role: str, data: dict[str, Any]) -> bool:
    """按需迁移被恢复的旧状态；不批量回写历史 change。"""
    expected_stages = ROLE_CONFIG[role]["stages"]
    old_stages = data.get("stages", {})
    if data.get("schema_version") == CURRENT_SCHEMA_VERSION and list(old_stages) == expected_stages:
        return normalize_active_stage(data)

    migrated_stages = {stage: old_stages.get(stage, "pending") for stage in expected_stages}
    previous_version = data.get("schema_version", 1)
    data["schema_version"] = CURRENT_SCHEMA_VERSION
    data["migrated_from_schema_version"] = previous_version
    data["stages"] = migrated_stages

    current_stage = data.get("current_stage", "")
    if current_stage not in migrated_stages or migrated_stages.get(current_stage) != "active":
        current_stage = next(
            (stage for stage, status in migrated_stages.items() if status == "active"),
            "",
        )
    if not current_stage:
        current_stage = next(
            (stage for stage, status in migrated_stages.items() if status == "pending"),
            "",
        )
    data["current_stage"] = current_stage
    normalize_active_stage(data)
    data["status"] = recompute_overall_status(data)
    return True


def ensure_state(
    role: str,
    change_name: str,
    *,
    trust: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    ensure_role(role)
    path = state_path(role, change_name)
    if path.exists() and not force:
        data = load_json(path)
        changed = migrate_state(role, data)
        if trust and not data.get("trust"):
            data["trust"] = True
            changed = True
        if changed:
            data["updated_at"] = now_iso()
            atomic_write_json(path, data)
        return data
    data = base_state(role, change_name, trust)
    atomic_write_json(path, data)
    return data


def save_state(role: str, change_name: str, data: dict[str, Any]) -> None:
    data["updated_at"] = now_iso()
    atomic_write_json(state_path(role, change_name), data)
    if role == "execution":
        sync_handoff_from_execution(change_name, data)


def recompute_overall_status(data: dict[str, Any]) -> str:
    values = list(data["stages"].values())
    if any(value == "failed" for value in values):
        return "failed"
    if values and all(value in {"completed", "skipped"} for value in values):
        return "completed"
    if any(value == "active" for value in values):
        return "active"
    if any(value == "pending" for value in values):
        return "active"
    return data.get("status", "active")


def sync_handoff_from_execution(change_name: str, execution_state: dict[str, Any]) -> None:
    path = handoff_path(change_name)
    if not path.exists():
        return
    handoff = load_json(path)
    if execution_state.get("status") == "completed":
        target_status = "completed"
    else:
        target_status = "execution_in_progress"
    if handoff.get("status") != target_status:
        handoff["status"] = target_status
        handoff["updated_at"] = now_iso()
        atomic_write_json(path, handoff)


def init_state_command(args: argparse.Namespace) -> None:
    role = args.role
    data = ensure_state(role, args.change_name, trust=args.trust, force=args.force)
    if role == "execution":
        sync_handoff_from_execution(args.change_name, data)
    print_json(
        {
            "status": "ok",
            "role": role,
            "change_name": args.change_name,
            "path": str(state_path(role, args.change_name)),
        }
    )


def set_stage_command(args: argparse.Namespace) -> None:
    role = args.role
    ensure_role(role)
    ensure_stage(role, args.stage)
    if args.status not in STAGE_STATUSES:
        fail(f"invalid stage status: {args.status}")

    data = ensure_state(role, args.change_name, trust=args.trust)

    if args.status == "active":
        # 激活某阶段时，把其他 active 阶段和它下游已结束的阶段重置为 pending，
        # 避免出现「两个 active」或「下游已完成但上游刚回退」的非法组合。
        stage_order = ROLE_CONFIG[role]["stages"]
        target_index = stage_order.index(args.stage)
        for index, stage in enumerate(stage_order):
            if stage == args.stage:
                continue
            if data["stages"][stage] == "active" or (
                index > target_index
                and data["stages"][stage] in {"completed", "failed", "skipped"}
            ):
                data["stages"][stage] = "pending"
        data["stages"][args.stage] = args.status
        data["current_stage"] = args.stage
        data["requires_confirmation"] = False
    else:
        data["stages"][args.stage] = args.status

    if args.overall_status == "paused":
        if not args.failure_class or not args.reason:
            fail("paused stage requires --failure-class and --reason")
        if args.failure_class not in FAILURE_CLASSES:
            fail(f"invalid failure class: {args.failure_class}")
        data["failure_cycle"] = int(data.get("failure_cycle", 0)) + 1
        data["requires_confirmation"] = True
        data["last_failure"] = {
            "stage": args.stage,
            "class": args.failure_class,
            "reason": args.reason,
            "recorded_at": now_iso(),
        }
        data["current_stage"] = args.stage
    elif data.get("current_stage") == args.stage and args.status in {
        "completed",
        "failed",
        "skipped",
    }:
        next_pending = next(
            (name for name, status in data["stages"].items() if status == "pending"),
            "",
        )
        data["current_stage"] = next_pending

    if args.overall_status:
        data["status"] = args.overall_status
    else:
        data["status"] = recompute_overall_status(data)

    if args.trust:
        data["trust"] = True

    save_state(role, args.change_name, data)
    print_json(
        {
            "status": "ok",
            "role": role,
            "change_name": args.change_name,
            "stage": args.stage,
            "stage_status": args.status,
            "state_path": str(state_path(role, args.change_name)),
        }
    )


def set_gate_command(args: argparse.Namespace) -> None:
    role = args.role
    ensure_role(role)
    ensure_stage(role, args.gate)
    if args.result not in GATE_RESULTS:
        fail(f"invalid gate result: {args.result}")

    data = ensure_state(role, args.change_name, trust=args.trust)
    gate_history = data.setdefault("gate_decisions", [])
    gate_history = [item for item in gate_history if item.get("gate") != args.gate]
    record: dict[str, Any] = {
        "gate": args.gate,
        "result": args.result,
        "decided_at": now_iso(),
    }
    if args.reason:
        record["reason"] = args.reason
    gate_history.append(record)
    data["gate_decisions"] = gate_history

    data["stages"][args.gate] = (
        "completed"
        if args.result == "passed"
        else "skipped"
        if args.result == "skipped"
        else "failed"
    )
    data["status"] = recompute_overall_status(data)
    if data.get("current_stage") == args.gate and data["stages"][args.gate] != "active":
        next_pending = next(
            (name for name, status in data["stages"].items() if status == "pending"),
            "",
        )
        data["current_stage"] = next_pending
    save_state(role, args.change_name, data)

    if role == "design" and args.result == "failed":
        handoff_file = handoff_path(args.change_name)
        if handoff_file.exists():
            handoff = load_json(handoff_file)
            handoff["status"] = "needs_design_revision"
            handoff["updated_at"] = now_iso()
            atomic_write_json(handoff_file, handoff)

    print_json(
        {
            "status": "ok",
            "role": role,
            "change_name": args.change_name,
            "gate": args.gate,
            "result": args.result,
        }
    )


def write_handoff_command(args: argparse.Namespace) -> None:
    ensure_state("design", args.change_name, trust=args.trust)
    optional_artifacts = args.optional or []
    required_artifacts = args.required or ["proposal.md", "design.md", "tasks.md"]

    missing = sorted(REQUIRED_HANDOFF_ARTIFACTS - set(required_artifacts))
    if missing:
        fail(f"handoff must require artifacts: {missing}")

    forbidden_optional = sorted(
        FORBIDDEN_HANDOFF_OPTIONAL_ARTIFACTS
        & set(str(item) for item in optional_artifacts)
    )
    if forbidden_optional:
        fail(f"handoff optional artifacts contain deprecated files: {forbidden_optional}")

    payload = {
        "schema_version": CURRENT_SCHEMA_VERSION,
        "change_name": args.change_name,
        "status": args.status,
        "design_gate_passed": args.design_gate_passed,
        "producer": {
            "ide": args.producer_ide,
            "skill": args.producer_skill,
            "updated_at": now_iso(),
        },
        "required_artifacts": required_artifacts,
        "optional_artifacts": optional_artifacts,
        "executor_notes": args.executor_note or [],
        "pending_risks": args.pending_risk or [],
        "gate_decisions": args.gate_decision or [],
    }
    atomic_write_json(handoff_path(args.change_name), payload)

    design_state = ensure_state("design", args.change_name, trust=args.trust)
    design_state["stages"]["write-handoff"] = "completed"
    design_state["current_stage"] = "write-handoff"
    design_state["status"] = (
        "completed" if args.status == "design_ready" else design_state.get("status", "active")
    )
    save_state("design", args.change_name, design_state)

    print_json(
        {
            "status": "ok",
            "change_name": args.change_name,
            "handoff_path": str(handoff_path(args.change_name)),
        }
    )


def validate_handoff_command(args: argparse.Namespace) -> None:
    handoff = load_json(handoff_path(args.change_name))
    errors: list[str] = []

    for field in ["schema_version", "change_name", "status", "design_gate_passed"]:
        if field not in handoff:
            errors.append(f"missing field: {field}")

    allowed_statuses = args.allow_status or [args.expect_status]
    if handoff.get("status") not in allowed_statuses:
        errors.append(
            "handoff status mismatch: expected one of "
            f"{allowed_statuses}, got '{handoff.get('status')}'"
        )

    if handoff.get("design_gate_passed") is not True:
        errors.append("design_gate_passed must be true")

    if args.check_artifacts:
        root = change_dir(args.change_name)
        for relative_path in handoff.get("required_artifacts", []):
            if not (root / relative_path).exists():
                errors.append(f"missing required artifact: {relative_path}")

    if errors:
        for item in errors:
            print(item, file=sys.stderr)
        raise SystemExit(1)

    print_json(
        {
            "status": "ok",
            "change_name": args.change_name,
            "handoff_path": str(handoff_path(args.change_name)),
            "handoff_status": handoff.get("status"),
        }
    )


def compare_stage_keys(role: str, data: dict[str, Any], errors: list[str]) -> None:
    expected = set(ROLE_CONFIG[role]["stages"])
    actual = set(data.get("stages", {}).keys())
    extra = sorted(actual - expected)
    missing = sorted(expected - actual)
    if extra:
        errors.append(f"{role} state has unexpected stages: {extra}")
    if missing:
        errors.append(f"{role} state misses stages: {missing}")


def validate_pipeline_structure_command(args: argparse.Namespace) -> None:
    """校验编排定义本身：阶段集合、状态文件阶段键、handoff 产物契约。"""
    errors: list[str] = []

    forbidden = sorted(FORBIDDEN_DESIGN_STAGES & set(DESIGN_STAGES))
    if forbidden:
        errors.append(f"design stages contain forbidden stages: {forbidden}")

    for stage in ["test-design", "implement", "code-review", "test-run", "gate-delivery", "archive"]:
        if stage not in EXECUTION_STAGES:
            errors.append(f"execution stages must include {stage}")

    if args.change_name:
        design_file = state_path("design", args.change_name)
        if design_file.exists():
            compare_stage_keys("design", load_json(design_file), errors)

        execution_file = state_path("execution", args.change_name)
        if execution_file.exists():
            compare_stage_keys("execution", load_json(execution_file), errors)

        handoff_file = handoff_path(args.change_name)
        if handoff_file.exists():
            handoff = load_json(handoff_file)
            required_artifacts = set(handoff.get("required_artifacts", []))
            missing = sorted(REQUIRED_HANDOFF_ARTIFACTS - required_artifacts)
            if missing:
                errors.append(f"handoff misses required artifacts: {missing}")
            forbidden_optional = sorted(
                FORBIDDEN_HANDOFF_OPTIONAL_ARTIFACTS
                & set(str(item) for item in handoff.get("optional_artifacts", []))
            )
            if forbidden_optional:
                errors.append(
                    f"handoff optional artifacts contain deprecated files: {forbidden_optional}"
                )
            test_plan = [
                item
                for item in handoff.get("required_artifacts", [])
                if str(item) == "test-plan.md"
            ]
            if test_plan:
                errors.append(
                    "handoff must not require test-plan.md: "
                    "测试设计由执行侧 test-design 生成 test-guides/，见 feature-exec"
                )

    if errors:
        for error in errors:
            print(error, file=sys.stderr)
        raise SystemExit(1)

    print_json(
        {
            "status": "ok",
            "checked": "pipeline-structure",
            "change_name": args.change_name or "",
        }
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Shared orchestrator state helper for feature-design and feature-exec."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    init_design = subparsers.add_parser("init-design")
    init_design.add_argument("change_name")
    init_design.add_argument("--trust", action="store_true")
    init_design.add_argument("--force", action="store_true")
    init_design.set_defaults(role="design", handler=init_state_command)

    init_execution = subparsers.add_parser("init-execution")
    init_execution.add_argument("change_name")
    init_execution.add_argument("--trust", action="store_true")
    init_execution.add_argument("--force", action="store_true")
    init_execution.set_defaults(role="execution", handler=init_state_command)

    set_stage = subparsers.add_parser("set-stage")
    set_stage.add_argument("role", choices=sorted(ROLE_CONFIG.keys()))
    set_stage.add_argument("change_name")
    set_stage.add_argument("stage")
    set_stage.add_argument("status", choices=sorted(STAGE_STATUSES))
    set_stage.add_argument(
        "--overall-status",
        choices=["active", "completed", "failed", "paused", "skipped"],
    )
    set_stage.add_argument("--failure-class", choices=sorted(FAILURE_CLASSES))
    set_stage.add_argument("--reason")
    set_stage.add_argument("--trust", action="store_true")
    set_stage.set_defaults(handler=set_stage_command)

    set_gate = subparsers.add_parser("set-gate")
    set_gate.add_argument("role", choices=sorted(ROLE_CONFIG.keys()))
    set_gate.add_argument("change_name")
    set_gate.add_argument("gate")
    set_gate.add_argument("result", choices=sorted(GATE_RESULTS))
    set_gate.add_argument("--reason")
    set_gate.add_argument("--trust", action="store_true")
    set_gate.set_defaults(handler=set_gate_command)

    write_handoff = subparsers.add_parser("write-handoff")
    write_handoff.add_argument("change_name")
    write_handoff.add_argument("--status", default="design_ready")
    write_handoff.add_argument(
        "--design-gate-passed",
        action=argparse.BooleanOptionalAction,
        default=True,
    )
    write_handoff.add_argument("--producer-ide", default=ROLE_CONFIG["design"]["owner_ide"])
    write_handoff.add_argument("--producer-skill", default=ROLE_CONFIG["design"]["skill_name"])
    write_handoff.add_argument("--required", action="append")
    write_handoff.add_argument("--optional", action="append")
    write_handoff.add_argument("--executor-note", action="append")
    write_handoff.add_argument("--pending-risk", action="append")
    write_handoff.add_argument("--gate-decision", action="append")
    write_handoff.add_argument("--trust", action="store_true")
    write_handoff.set_defaults(handler=write_handoff_command)

    validate_handoff = subparsers.add_parser("validate-handoff")
    validate_handoff.add_argument("change_name")
    validate_handoff.add_argument("--expect-status", default="design_ready")
    validate_handoff.add_argument("--allow-status", action="append")
    validate_handoff.add_argument("--check-artifacts", action="store_true")
    validate_handoff.set_defaults(handler=validate_handoff_command)

    validate_structure = subparsers.add_parser("validate-structure")
    validate_structure.add_argument("change_name", nargs="?", default="")
    validate_structure.set_defaults(handler=validate_pipeline_structure_command)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.handler(args)


if __name__ == "__main__":
    main()
