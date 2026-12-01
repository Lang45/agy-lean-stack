"""Contract and hygiene checks for the Antigravity-native agy-lean-stack plugin."""

from __future__ import annotations

import json
import re
import unicodedata
import unittest
from pathlib import Path
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
RULES_FILE = ROOT / "rules" / "AGENTS.md"
SWARM_SKILL = ROOT / "skills" / "lean-swarm" / "SKILL.md"
SIMPLIFY_SKILL = ROOT / "skills" / "lean-simplify" / "SKILL.md"

ALLOWED_MANIFEST_KEYS = {
    "name",
    "displayName",
    "version",
    "description",
    "logo",
    "suggestedPrompts",
    "author",
    "homepage",
    "repository",
    "disabled",
}


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def parse_frontmatter(text: str) -> dict[str, str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise AssertionError("missing opening frontmatter")
    end_idx = None
    for idx in range(1, len(lines)):
        if lines[idx].strip() == "---":
            end_idx = idx
            break
    if end_idx is None:
        raise AssertionError("missing closing frontmatter")

    result: dict[str, str] = {}
    block_key: str | None = None
    block_lines: list[str] = []

    def flush_block() -> None:
        nonlocal block_key, block_lines
        if block_key is not None:
            result[block_key] = "\n".join(line.strip() for line in block_lines).strip()
            block_key = None
            block_lines = []

    for line in lines[1:end_idx]:
        if block_key is not None:
            if not line.strip() or line.startswith((" ", "\t")):
                block_lines.append(line)
                continue
            flush_block()
        if ":" in line:
            key, value = line.split(":", 1)
            key = key.strip()
            value = value.strip()
            if value in (">", ">-", "|", "|-"):
                block_key = key
                block_lines = []
            else:
                result[key] = value
    flush_block()
    return result


def extract_markdown_links(text: str) -> list[str]:
    targets: list[str] = []
    fence = ""
    for line in text.splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if marker:
            run, suffix = marker.groups()
            if not fence:
                fence = run
            elif run[0] == fence[0] and len(run) >= len(fence) and not suffix.strip():
                fence = ""
            continue
        if fence:
            continue
        cleaned = re.sub(r"`[^`]*`", "", line)
        targets.extend(re.findall(r"\[[^]]*\]\(([^)]+)\)", cleaned))
    return targets


def heading_ids(text: str) -> set[str]:
    result: set[str] = set()
    seen: dict[str, int] = {}
    fence = ""
    for line in text.splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})(.*)$", line)
        if marker:
            run, suffix = marker.groups()
            if not fence:
                fence = run
            elif run[0] == fence[0] and len(run) >= len(fence) and not suffix.strip():
                fence = ""
            continue
        if fence:
            continue
        match = re.match(r"^#{1,6}\s+(.+)", line)
        if not match:
            continue
        title = re.sub(r"\[([^]]+)\]\([^)]*\)", r"\1", match[1]).strip().strip("#").strip().lower()
        slug = "".join(c for c in title if unicodedata.category(c)[0] in "LN" or c in " _-").replace(" ", "-")
        number = seen.get(slug, 0)
        seen[slug] = number + 1
        result.add(slug + (f"-{number}" if number else ""))
    return result


class AgyPluginContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.manifest = json.loads(read(ROOT / "plugin.json"))
        cls.rules = read(RULES_FILE)
        cls.swarm = read(SWARM_SKILL)
        cls.swarm_exec = read(ROOT / "skills" / "lean-swarm" / "references" / "swarm-execution.md")
        cls.win_exec = read(ROOT / "skills" / "lean-swarm" / "references" / "windows-exec.md")
        cls.simplify = read(SIMPLIFY_SKILL)
        cls.readme = read(ROOT / "README.md")
        cls.markdown_files = [
            ROOT / "README.md",
            RULES_FILE,
            *sorted((ROOT / "skills").rglob("*.md")),
        ]

    def test_manifest_follows_official_whitelist_and_prompt_bounds(self) -> None:
        keys = set(self.manifest)
        self.assertTrue(keys.issubset(ALLOWED_MANIFEST_KEYS), f"unexpected manifest keys: {keys - ALLOWED_MANIFEST_KEYS}")
        self.assertEqual(self.manifest["name"], "agy-lean-stack")
        prompts = self.manifest.get("suggestedPrompts")
        self.assertIsInstance(prompts, list)
        self.assertGreaterEqual(len(prompts), 1)
        self.assertLessEqual(len(prompts), 3)
        for index, prompt in enumerate(prompts):
            self.assertIsInstance(prompt, str)
            self.assertTrue(prompt.strip())
            self.assertLessEqual(len(prompt), 128, f"suggestedPrompts[{index}] exceeds 128 chars")

    def test_rules_have_no_frontmatter_and_stay_lightweight(self) -> None:
        self.assertFalse(self.rules.lstrip().startswith("---"))
        # Official Antigravity per-file cap is 24,000 bytes; keep the always-on rule lean (< 4,000 bytes).
        self.assertLess(RULES_FILE.stat().st_size, 4000)
        self.assertIn("swarm", self.rules)
        self.assertIn("lean-swarm", self.rules)
        self.assertIn("lean-simplify", self.rules)

    def test_skills_have_valid_frontmatter_and_concise_entry_size(self) -> None:
        for skill_path, expected_name in ((SWARM_SKILL, "lean-swarm"), (SIMPLIFY_SKILL, "lean-simplify")):
            content = read(skill_path)
            frontmatter = parse_frontmatter(content)
            self.assertEqual(frontmatter.get("name"), expected_name)
            self.assertTrue(frontmatter.get("description"))
            self.assertLess(skill_path.stat().st_size, 10000)

    def test_lean_swarm_orchestrates_native_swarm_parallelism_and_guards(self) -> None:
        for required in (
            'action:"title"',
            'action:"add"',
            'workspace:"share"',
            'workspace:"inherit"',
            'action:"kill"',
            "plan.json",
            "Reactive Wakeup",
            "质量与完成时间两项原则",
            "默认按切片数在同一回合一次性并发派出",
            "轻中型并行切片",
            "唯一完整读取者",
            "共享热点",
            "先合入再清理",
            "非版本库目录",
            "waiting",
            "说明切换原因",
            "fork",
            "narrator",
            "Screenshot:",
            "git push",
            "schedule(",
            "run_workflow",
            "/boost",
            "/teamwork",
        ):
            self.assertIn(required, self.swarm)
        self.assertIn("禁止自行调用", self.swarm + self.swarm_exec)
        self.assertIn("NotificationTimeoutSeconds", self.win_exec)

    def test_lean_simplify_keeps_minimal_path_delivery_and_positive_chain(self) -> None:
        for required in (
            "多目标推进与逐项交付",
            "最小完整方法",
            "过程反馈",
            "条件性验证与正向业务链",
            "日常精简与反过度工程",
            "NotificationTimeoutSeconds",
            "schedule(",
            "/plan",
            "/compact",
        ):
            self.assertIn(required, self.simplify)
        verification = read(ROOT / "skills" / "lean-simplify" / "references" / "verification.md")
        anti = read(ROOT / "skills" / "lean-simplify" / "references" / "anti-overengineering.md")
        self.assertIn("正向业务链", verification)
        self.assertIn("BROWSER_HOST_FACTS", verification)
        self.assertIn("日常代码精简", anti)

    def test_all_local_markdown_links_and_fragments_resolve(self) -> None:
        headings = {p.resolve(): heading_ids(read(p)) for p in self.markdown_files}
        for path in self.markdown_files:
            for target in extract_markdown_links(read(path)):
                if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", target) or target.startswith("//"):
                    continue
                local, separator, fragment = target.partition("#")
                local = unquote(local)
                destination = (path.parent / local).resolve() if local else path.resolve()
                with self.subTest(source=str(path.relative_to(ROOT)), target=target):
                    self.assertTrue(destination.is_file(), f"missing Markdown target: {destination}")
                    if separator:
                        self.assertIn(unquote(fragment), headings.get(destination, set()))

    def test_helper_parsers_handle_crlf_multiline_yaml_and_code_fences(self) -> None:
        crlf_doc = "---\r\nname: demo\r\ndescription: >-\r\n  line one\r\n  line two\r\n---\r\n# Body\r\n"
        parsed = parse_frontmatter(crlf_doc)
        self.assertEqual(parsed["name"], "demo")
        self.assertEqual(parsed["description"], "line one\nline two")

        sample_md = (
            "[real](skills/lean-swarm/SKILL.md)\n"
            "`[inline](does/not/exist.md)`\n"
            "```markdown\n"
            "[fenced](does/not/exist.md)\n"
            "```\n"
        )
        self.assertEqual(extract_markdown_links(sample_md), ["skills/lean-swarm/SKILL.md"])


if __name__ == "__main__":
    unittest.main()
