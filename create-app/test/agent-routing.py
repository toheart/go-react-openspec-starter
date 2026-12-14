"""在生成项目根目录验证 starter 的角色配置，不限制使用者后续定制。"""
import tomllib
import unittest
from pathlib import Path


class AgentRoutingTest(unittest.TestCase):
    def test_role_models(self):
        groups = {
            ("gpt-6.3-astra", "high"): ("frontend-implementer", "backend-implementer-complex"),
            ("gpt-6.2-sol", "high"): (
                "backend-implementer", "qa-test-planner", "backend-reviewer",
                "backend-arch-reviewer", "frontend-reviewer", "reviewer",
            ),
            ("gpt-6.2-sol", "medium"): ("explorer", "test-writer", "experience-reviewer"),
            ("gpt-5.6-luna", "medium"): ("qa-tester",),
        }
        expected = {role: pair for pair, roles in groups.items() for role in roles}
        files = {file.stem: file for file in Path(".codex/agents").glob("*.toml")}
        self.assertEqual(files.keys(), expected.keys())
        for role, file in files.items():
            with self.subTest(role=role):
                config = tomllib.loads(file.read_text(encoding="utf-8"))
                self.assertEqual(config["name"], role)
                self.assertTrue(config["developer_instructions"].strip())
                self.assertEqual((config["model"], config["model_reasoning_effort"]), expected[role])
                if role == "frontend-implementer":
                    # 前端角色必须直接写代码，不能配好模型后又默认转交外部 CLI。
                    self.assertNotIn("cursor-frontend.py", config["developer_instructions"])

    def test_workflow_routing(self):
        skills = Path(".agents/skills")
        for path, role in (
            ("feature-exec/SKILL.md", "backend-implementer-complex"),
            ("bugfix/SKILL.md", "backend-implementer-complex"),
            ("feature-exec/references/experience-review.md", "experience-reviewer"),
        ):
            with self.subTest(path=path):
                self.assertIn(f"`{role}`", (skills / path).read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
