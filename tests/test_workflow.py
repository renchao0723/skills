"""Validate bundle wiring and reproduce the Git and TypeScript failure cases."""

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

import yaml
from scripts.sync_skills import ROOT, skill_name


class BundleTests(unittest.TestCase):
    def test_portable_skill_metadata_and_markdown_body(self):
        for source in ROOT.glob("*/SKILL.md"):
            with self.subTest(skill=source.parent.name):
                text = source.read_text(encoding="utf-8")
                self.assertTrue(text.startswith("---\n"))
                header, delimiter, body = text[4:].partition("\n---\n")
                self.assertTrue(delimiter)
                fields = yaml.safe_load(header)
                self.assertIsInstance(fields, dict)
                allowed = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
                if source.parent.name == "upskill":
                    # Claude Code must not start a session-history review implicitly.
                    allowed.add("disable-model-invocation")
                    self.assertIs(fields.get("disable-model-invocation"), True)
                self.assertLessEqual(set(fields), allowed)
                self.assertEqual(fields["name"], source.parent.name)
                self.assertLessEqual(len(fields["name"]), 64)
                description = fields["description"]
                self.assertIsInstance(description, str)
                self.assertTrue(description.strip())
                self.assertLessEqual(len(description), 1024)
                self.assertNotRegex(description, r"[<>]")
                # A tool grant after the YAML delimiter would be ordinary prose.
                self.assertTrue(body.lstrip().startswith("# "))

    def test_specialists_resolve_and_readme_uses_the_same_names(self):
        names = {}
        for source in ROOT.glob("*/SKILL.md"):
            name = skill_name(source.parent)
            self.assertNotIn(name, names)
            names[name] = source.relative_to(ROOT).as_posix()
        self.assertIn("release-notes", names)
        self.assertIn("performance-optimization", names)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"**{len(names)} 个 Skills**", readme)
        links = re.findall(r"\[([\w-]+)\]\(([^)]+/SKILL.md)\)", readme)
        self.assertEqual(names, dict(links))
        main = (ROOT / names.pop("frontend-ai-workflow")).read_text(encoding="utf-8")
        routes = re.findall(r"^\| [^|\n]+ \| \x60([a-z0-9-]+)\x60 \|", main, re.M)
        self.assertCountEqual(routes, names)

    def test_local_links_and_ui_metadata(self):
        for path in [ROOT / "README.md", *ROOT.glob("*/SKILL.md"),
                     *ROOT.glob("frontend-ai-workflow/references/*.md")]:
            for url in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
                if "://" not in url and not url.startswith("#"):
                    self.assertTrue((path.parent / url.split("#")[0]).is_file(), (path, url))
        for path in ROOT.glob("*/agents/openai.yaml"):
            interface = yaml.safe_load(path.read_text(encoding="utf-8"))["interface"]
            self.assertTrue(interface["display_name"], path)
            self.assertTrue(interface["short_description"], path)


class WorkflowMenuTests(unittest.TestCase):
    """Check the choices users can compose from the shipped Markdown tables."""

    @staticmethod
    def rows(filename):
        path = ROOT / "frontend-ai-workflow/references" / filename
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.startswith("|") and line.endswith("|"):
                cells = [value.strip() for value in line[1:-1].split("|")]
                if any(char.isdigit() for char in cells[0]):
                    yield cells

    def test_menu_options_and_tasks_resolve(self):
        menu = [key for row in self.rows("workflow-menu.md") for key in row[::2]]
        workflows = [key for key, *_ in self.rows("workflow-presets.md") if key.isdecimal()]
        self.assertCountEqual(menu, ["1", *workflows, "11", "12"])
        sources = {skill_name(path.parent) for path in ROOT.glob("*/SKILL.md")}
        task_ids = set()
        for task, _, source, _ in self.rows("task-catalog.md"):
            self.assertNotIn(task, task_ids)
            task_ids.add(task)
            self.assertIn(source, sources | {"主流程"}, task)

    def test_templates_use_available_steps_and_preserve_scope(self):
        tasks = {row[0] for row in self.rows("task-catalog.md")}
        templates = {}
        for key, _, recipe, *_ in self.rows("workflow-presets.md"):
            if key.isdecimal():
                continue
            steps = [step.strip() for step in recipe.split("+")]
            self.assertNotIn(key, templates)
            self.assertEqual(len(steps), len(set(steps)), key)
            self.assertLessEqual(set(steps), tasks, key)
            # Never opt users into a commit, full-project scan or test setup.
            self.assertFalse({"E2", "D2", "C1"}.intersection(steps), key)
            templates[key] = set(steps)
        self.assertLessEqual({f"F{i}" for i in range(1, 9)}, templates.keys())
        self.assertLessEqual(templates["F1"], {"A1", "A3", "A4"})
        self.assertIn("A4", templates["F1"])
        self.assertEqual(templates["F7"], {"C2", "C3", "C5"})
        self.assertEqual(templates["F8"], {"C3", "D1", "E1"})


class Sandbox(unittest.TestCase):
    def setUp(self):
        workspace = tempfile.TemporaryDirectory()
        self.addCleanup(workspace.cleanup)
        self.repo = Path(workspace.name).resolve()

    def write(self, filename, text):
        (self.repo / filename).write_text(text, encoding="utf-8")


class ReviewScopeTests(Sandbox):
    def git(self, *args):
        return subprocess.check_output([
            "git", "-c", "user.name=Workflow Test", "-c", "user.email=test@example.invalid",
            "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false",
            "-c", f"core.hooksPath={self.repo / 'no-hooks'}", *args
        ], cwd=self.repo)

    def inspect(self, *args, cwd=None):
        tool = ROOT / "code-review/scripts/review_scope.py"
        return subprocess.run([sys.executable, "-B", str(tool), *args],
                              cwd=cwd or self.repo, capture_output=True)

    def setUp(self):
        super().setUp()
        self.git("init", "-q", "-b", "main")
        self.write("orders.ts", "export const page = 1\n")
        self.write("notes.txt", "old\n")
        self.write(".gitignore", "*.tmp\n")
        self.git("add", "--", "orders.ts", "notes.txt", ".gitignore")
        self.git("commit", "-qm", "initial")
        self.git("switch", "-q", "-c", "feature")

    def test_empty_branch_diff_still_lists_all_worktree_sources(self):
        self.write("orders.ts", "export const page = 2\n")
        self.write("notes.txt", "user staged\n")
        self.git("add", "--", "notes.txt")
        self.write("notes.txt", "user staged\nuser unstaged\n")
        (self.repo / "tests").mkdir()
        self.write("tests/订单 1.ts", "export {}\n")
        self.write("ignored.tmp", "ignore")
        self.write("other.test.ts", "export {}\n")
        before = self.git("diff", "--cached"), self.git("diff"), self.git("status", "--short")
        result = self.inspect("--base", "main", cwd=self.repo / "tests")
        self.assertEqual(result.returncode, 0, result.stderr)
        scope = json.loads(result.stdout)
        self.assertEqual(scope["committed"], [])
        self.assertEqual(scope["staged"], ["notes.txt"])
        self.assertCountEqual(scope["unstaged"], ["orders.ts", "notes.txt"])
        self.assertCountEqual(scope["untracked"], ["tests/订单 1.ts", "other.test.ts"])
        self.assertEqual(before, (self.git("diff", "--cached"), self.git("diff"),
                                  self.git("status", "--short")))

    def test_path_commit_preserves_preexisting_index_and_workspace(self):
        self.write("notes.txt", "user staged\n")
        self.git("add", "--", "notes.txt")
        self.write("notes.txt", "user staged\nuser unstaged\n")
        before = self.git("diff", "--cached"), self.git("diff")
        self.write("orders.ts", "export const page = 2\n")
        self.git("add", "--", "orders.ts")
        self.git("commit", "--only", "-qm", "page change", "--", "orders.ts")
        self.assertEqual(before, (self.git("diff", "--cached"), self.git("diff")))
        scope = json.loads(self.inspect("--base", "main").stdout)
        self.assertEqual(scope["committed"], ["orders.ts"])
        self.assertEqual(scope["staged"], ["notes.txt"])
        self.assertEqual(scope["unstaged"], ["notes.txt"])

    def test_missing_base_is_an_error_not_an_empty_diff(self):
        result = self.inspect("--base", "missing-ref")
        self.assertEqual(result.returncode, 2)
        self.assertFalse(result.stdout)


class FinalValidationTests(Sandbox):
    def test_type_check_after_ui_finds_a_regression(self):
        compiler = os.environ.get("TSC_JS")
        if compiler:
            command = ["node", str(Path(compiler).resolve())]
        elif shutil.which("tsc"):
            command = [shutil.which("tsc")]
        else:
            self.skipTest("Set TSC_JS to a local typescript/bin/tsc or install tsc")

        def check():
            return subprocess.run(
                command + ["--strict", "--skipLibCheck", "--noEmit", "orders.ts", "view.ts"],
                cwd=self.repo, capture_output=True, text=True,
            )

        self.write("orders.ts", "export type Order = { state: string; status?: string }\n")
        imported = "import type { Order } from './orders';\n"
        render = "export const render = (o: Order): string => "
        self.write("view.ts", imported + render + "o.state\n")
        baseline = check()
        self.assertEqual(baseline.returncode, 0, baseline.stdout + baseline.stderr)
        self.write("view.ts", imported + render + "o.status\n")
        final = check()
        self.assertNotEqual(final.returncode, 0)
        self.assertIn("TS2322", final.stdout)
        self.write("view.ts", imported + render + "o.status ?? o.state\n")
        repaired = check()
        self.assertEqual(repaired.returncode, 0, repaired.stdout + repaired.stderr)
