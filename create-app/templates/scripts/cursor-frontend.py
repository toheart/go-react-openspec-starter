#!/usr/bin/env python3
"""按需手动调用 Cursor 的前端工具。标准输入为单个 UTF-8 任务包，--probe 只探测模型选择。"""
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PREFERRED = "gemini-4-neon"


def cursor_cli():
    for name in ("cursor-agent", "agent", "grok"):
        path = shutil.which(name)
        if not path or (os.name == "nt" and Path(path).suffix.lower() != ".exe"):
            continue
        try:
            help_text = subprocess.run([path, "--help"], capture_output=True, text=True,
                                       encoding="utf-8", errors="replace", timeout=10)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if help_text.returncode != 0:
            continue
        if "Cursor Agent" in help_text.stdout and "--list-models" in help_text.stdout:
            return [path], False
        if "Grok Build TUI" in help_text.stdout and "--single" in help_text.stdout:
            return [path], True
    return None


def dispatch(cli, task, *, probe=False, unified=False):
    try:
        listing = subprocess.run([*cli, "models" if unified else "--list-models"], cwd=ROOT, capture_output=True,
                                 encoding="utf-8", errors="replace", timeout=20)
        output = re.sub(r"\x1b\[[0-?]*[ -/]*[@-~]", "", listing.stdout + "\n" + listing.stderr)
        # 匹配模型列表的 ID 列，跳过提示语、显示名称和带后缀的其他模型。
        listed = listing.returncode == 0 and any(
            re.fullmatch(r"(?:[-*]\s+)?" + re.escape(PREFERRED) + r"(?:\s+.*)?", line.strip())
            for line in output.splitlines()
        )
        if unified and "Failed to fetch models" in output:
            print("Live model catalog unavailable; using locally listed models.", file=sys.stderr)
    except (OSError, subprocess.TimeoutExpired):
        listed = False
    print("Cursor model selection:", PREFERRED if listed else "CLI default (no override)", file=sys.stderr, flush=True)
    if probe:
        return 0
    instructions = (
        "Complete only the assigned frontend implementation in the current workspace. "
        "Read the project and frontend rules plus the implementation requirements in "
        ".codex/agents/frontend-implementer.toml. You are the Cursor executor: do not "
        "invoke this dispatcher or delegate again. Preserve existing changes. Edit only "
        "the assigned frontend files and tests. Report changed files and test results.\n\n"
    )
    command = [*cli]
    if not unified:
        command.append("--print")
    if listed:
        command.extend(["--model", PREFERRED])
    # 任务始终作为单一 argv 传递，不插入 shell；进入执行后不自动重发。
    command.extend(["--single" if unified else "--", instructions + task])
    return subprocess.run(command, cwd=ROOT, stdin=subprocess.DEVNULL).returncode


def main():
    args = sys.argv[1:]
    if args not in ([], ["--probe"]):
        print("Usage: cursor-frontend.py [--probe]", file=sys.stderr)
        return 2
    cli = cursor_cli()
    if not cli:
        print("Cursor CLI not found; use the native frontend implementer.", file=sys.stderr)
        return 127
    task = "" if args else sys.stdin.buffer.read().decode("utf-8-sig").strip()
    if not args and not task:
        print("Expected a frontend task on standard input.", file=sys.stderr)
        return 2
    command, unified = cli
    return dispatch(command, task, probe=bool(args), unified=unified)


if __name__ == "__main__":
    raise SystemExit(main())
