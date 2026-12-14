"""验证执行器的模型选择、任务边界和失败后的调用次数。"""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

SCRIPTS = next(p for p in Path(__file__).resolve().parents if p.name == "scripts")
spec = importlib.util.spec_from_file_location("cursor_frontend", SCRIPTS / "cursor-frontend.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class CursorFrontendTests(unittest.TestCase):
    def test_missing_native_cli_returns_to_codex(self):
        with (
            patch.object(runner, "cursor_cli", return_value=None),
            patch.object(runner.os, "name", "nt"),
            patch.object(runner.shutil, "which", return_value="available"),
            patch.object(runner.subprocess, "run") as launch,
            contextlib.redirect_stderr(io.StringIO()),
        ):
            for args in ([], ["--probe"]):
                with self.subTest(args=args), patch.object(sys, "argv", ["cursor-frontend.py", *args]):
                    self.assertEqual(runner.main(), 127)
                    launch.assert_not_called()

    def test_command_delivery(self):
        for models, listing_exit, unified, expected in [
            ("\x1b[32mgemini-4-neon\x1b[0m - Gemini", 0, False, ["--model", "gemini-4-neon"]),
            ("gemini-4-neon-preview - Gemini", 0, False, []),
            ("No models available for this account.", 0, False, []),
            ("gemini-4-neon", 1, False, []),
            ("  - gemini-4-neon", 0, True, ["--model", "gemini-4-neon"]),
            ("  * grok-build (default)", 0, True, []),
        ]:
            with self.subTest(models=models, status=listing_exit), tempfile.TemporaryDirectory() as temp:
                root = Path(temp)
                cli = root / "cli.py"
                cli.write_text(
                    "import json, sys\nfrom pathlib import Path\n"
                    f"if sys.argv[1:] == {[('models' if unified else '--list-models')]!r}:\n"
                    f"    print({models!r}); sys.exit({listing_exit})\n"
                    "with Path('calls').open('a', encoding='utf-8') as log:\n"
                    "    print(json.dumps(sys.argv[1:]), file=log)\n"
                    "sys.exit(9)\n", encoding="utf-8")
                with patch.object(runner, "ROOT", root), contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(runner.dispatch([sys.executable, str(cli)], "", probe=True, unified=unified), 0)
                    self.assertFalse((root / "calls").exists())
                    task = "修正标题\n保留引号 ' 和 $(example)"
                    self.assertEqual(runner.dispatch([sys.executable, str(cli)], task, unified=unified), 9)
                calls = (root / "calls").read_text(encoding="utf-8").splitlines()
                self.assertEqual(len(calls), 1)
                argv = json.loads(calls[0])
                flags = [*expected, "--single"] if unified else ["--print", *expected, "--"]
                self.assertEqual(argv[:-1], flags)
                self.assertTrue(argv[-1].endswith(task))
