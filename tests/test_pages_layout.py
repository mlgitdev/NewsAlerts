"""Contract tests for folder-based GitHub Pages Wiki-style layout (_config.yml, _layouts, _includes)."""
from __future__ import annotations

import html
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestGitHubPagesWikiLayout(unittest.TestCase):
    def test_config_yml_enables_default_layout_and_excludes_code_dirs(self):
        cfg = (ROOT / "_config.yml").read_text(encoding="utf-8")
        self.assertIn("baseurl: /NewsAlerts", cfg)
        self.assertIn("layout: default", cfg)
        for excluded in ("app", "tests", "scripts", ".venv", ".worktrees", "docs/wiki/_Sidebar.md", "docs/wiki/_Footer.md"):
            self.assertIn(excluded, cfg)
        # assets/ and docs/img/ must NOT be excluded so images load on Pages
        self.assertNotIn("\n  - assets\n", cfg)
        self.assertNotIn("\n  - docs/img\n", cfg)

    def test_default_layout_wires_styles_sidebar_content_and_footer(self):
        layout = (ROOT / "_layouts" / "default.html").read_text(encoding="utf-8")
        self.assertIn("{% include styles.html %}", layout)
        self.assertIn("{% include sidebar.html %}", layout)
        self.assertIn("{{ content }}", layout)
        self.assertIn("{% include footer.html %}", layout)

    def test_sidebar_internal_links_resolve_to_existing_repo_pages(self):
        sidebar = (ROOT / "_includes" / "sidebar.html").read_text(encoding="utf-8")
        # Extract all relative_url Liquid paths in sidebar.html
        paths = re.findall(r"\{\{\s*'([^']+)'\s*\|\s*relative_url\s*\}\}", sidebar)
        self.assertGreater(len(paths), 12)
        for raw_p in paths:
            p = html.unescape(raw_p)
            if p == "/":
                self.assertTrue((ROOT / "README.md").is_file())
            elif p == "/download/":
                self.assertTrue((ROOT / "docs" / "download.md").is_file())
            elif p == "/roadmap/":
                self.assertTrue((ROOT / "docs" / "ROADMAP.md").is_file())
            elif p == "/polls/":
                self.assertTrue((ROOT / "docs" / "POLLS.md").is_file())
            else:
                rel = p.lstrip("/")
                target = ROOT / f"{rel}.md"
                self.assertTrue(target.is_file(), f"Sidebar link '{p}' does not resolve to {target}")

    def test_footer_contains_wiki_parity_links(self):
        footer = (ROOT / "_includes" / "footer.html").read_text(encoding="utf-8")
        self.assertIn("NewsAlerts", footer)
        self.assertIn("@mlgitdev", footer)
        self.assertIn("/download/", footer)
        self.assertIn("/roadmap/", footer)
        self.assertIn("/polls/", footer)
        self.assertIn("https://github.com/mlgitdev/NewsAlerts/wiki", footer)

    def test_community_polls_page_and_references_exist(self):
        polls = (ROOT / "docs" / "POLLS.md").read_text(encoding="utf-8")
        self.assertIn("permalink: /polls/", polls)
        self.assertIn("https://github.com/mlgitdev/NewsAlerts/discussions/178", polls)
        self.assertIn("https://github.com/mlgitdev/NewsAlerts/issues/173", polls)
        self.assertIn("https://github.com/mlgitdev/NewsAlerts/discussions/categories/polls", polls)

        layout = (ROOT / "_layouts" / "default.html").read_text(encoding="utf-8")
        self.assertIn("/polls/", layout)

        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("https://mlgitdev.github.io/NewsAlerts/polls", readme)
        self.assertIn("https://github.com/mlgitdev/NewsAlerts/discussions/178", readme)
        self.assertIn("docs/POLLS.md", readme)

    def test_spec_documents_pages_wiki_layout(self):
        spec = (ROOT / "docs" / "SPEC.md").read_text(encoding="utf-8")
        self.assertIn("_config.yml", spec)
        self.assertIn("_layouts/default.html", spec)
        self.assertIn("sidebar.html", spec)
        self.assertIn("footer.html", spec)

    def test_all_published_markdown_tables_are_kramdown_valid(self):
        md_files = [ROOT / "README.md"] + sorted((ROOT / "docs").rglob("*.md"))
        violations = []
        for path in md_files:
            if path.name == "AGENTS.md":
                continue
            lines = path.read_text(encoding="utf-8").splitlines()
            raw_details_depth = 0
            for idx, line in enumerate(lines, 1):
                stripped = line.strip()
                if re.match(r"^<details(?:\s[^>]*)?>", stripped, re.IGNORECASE):
                    if not re.search(r'markdown\s*=\s*"1"', stripped, re.IGNORECASE):
                        raw_details_depth += 1
                if re.match(r"^</details>", stripped, re.IGNORECASE) and raw_details_depth > 0:
                    raw_details_depth -= 1
                if stripped.startswith("|") and ("—" in stripped or "–" in stripped) and re.fullmatch(r"[\s|:\-—–]+", stripped):
                    violations.append(f"{path.relative_to(ROOT)}:{idx} non-ASCII table delimiter")
                if idx > 1 and stripped.startswith("|") and stripped.endswith("|") and stripped.count("|") >= 3:
                    is_table_header = idx < len(lines) and bool(re.fullmatch(r"[\s|:\-—–]+", lines[idx].strip()))
                    if is_table_header:
                        prev = lines[idx - 2].strip()
                        if prev and not prev.startswith("|"):
                            violations.append(f"{path.relative_to(ROOT)}:{idx} missing blank line before pipe table")
                        if raw_details_depth > 0:
                            violations.append(f"{path.relative_to(ROOT)}:{idx} pipe table inside raw <details> block (Kramdown ignores it)")
        self.assertEqual(violations, [], f"Kramdown table formatting errors found: {violations}")


if __name__ == "__main__":
    unittest.main()
