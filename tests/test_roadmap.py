"""Contract tests for NewsAlerts' public Feature Roadmap SSOT and cross-surface agent synchronization."""
from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class TestFeatureRoadmapSSOT(unittest.TestCase):
    def test_roadmap_page_exists_with_pages_frontmatter_and_core_tracks(self):
        roadmap_path = ROOT / "docs" / "ROADMAP.md"
        self.assertTrue(roadmap_path.is_file(), "Missing docs/ROADMAP.md")
        text = roadmap_path.read_text(encoding="utf-8")

        # GitHub Pages Jekyll frontmatter for /roadmap/
        self.assertTrue(text.startswith("---\n"), "docs/ROADMAP.md must start with YAML frontmatter")
        self.assertIn("permalink: /roadmap/", text)
        self.assertIn("layout: default", text)

        # Scope boundary: features & enhancements only (bug fixes excluded) + user-directed feat issue creation
        self.assertIn("bug fixes", text.lower())
        self.assertIn("feat", text)
        # Option A: dedicated bottom Shipped Features table keeping active Tracks strictly unshipped
        self.assertIn("## ✅ Shipped Features", text)
        self.assertIn("releases/v3.6.0.md", text)

        # Core feature tracks & active issue correlation
        for required in (
            "#149",
            "#153",
            "#160",
            "8-K",
            "AlphAI",
            "Benzinga",
            "Agentic AI",
            "MCP",
            "Skills",
            "JSON",
            "Homebrew",
            "SignPath",
        ):
            self.assertIn(required, text, f"docs/ROADMAP.md missing expected roadmap topic/link: {required}")

    def test_roadmap_is_linked_from_readme_pages_wiki_and_spec(self):
        checks = {
            "README.md": ("docs/ROADMAP.md", "https://mlgitdev.github.io/NewsAlerts/roadmap"),
            "docs/download.md": ("../roadmap", "https://mlgitdev.github.io/NewsAlerts/roadmap"),
            "docs/SPEC.md": ("ROADMAP.md",),
            "docs/wiki/Home.md": ("https://mlgitdev.github.io/NewsAlerts/roadmap",),
            "docs/wiki/_Sidebar.md": ("https://mlgitdev.github.io/NewsAlerts/roadmap",),
            "_layouts/default.html": ("'/roadmap/'",),
            "_includes/sidebar.html": ("'/roadmap/'",),
            "_includes/footer.html": ("'/roadmap/'",),
        }
        for rel, tokens in checks.items():
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertTrue(
                any(tok in text for tok in tokens),
                f"{rel} must link to the Feature Roadmap ({tokens})",
            )

    def test_agent_guides_and_skills_enforce_roadmap_sync_protocol(self):
        for rel in (
            "AGENTS.md",
            "docs/AGENTS.md",
            ".agents/skills/spec-sync/SKILL.md",
            ".agents/skills/issue/SKILL.md",
        ):
            text = (ROOT / rel).read_text(encoding="utf-8")
            self.assertIn("docs/ROADMAP.md", text, f"{rel} must reference docs/ROADMAP.md SSOT")

        docs_agents = (ROOT / "docs" / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("fix:", docs_agents)
        issue_skill = (ROOT / ".agents" / "skills" / "issue" / "SKILL.md").read_text(encoding="utf-8")
        self.assertIn("Planned", issue_skill)

    def test_mcp_ready_service_contract_and_two_phase_mcp_roadmap(self):
        roadmap = (ROOT / "docs" / "ROADMAP.md").read_text(encoding="utf-8")
        for token in (
            "In-App NewsAlerts MCP Server",
            "Headless / Standalone NewsAlerts MCP Server",
            "--mcp",
            "MCP-Ready",
        ):
            self.assertIn(token, roadmap, f"docs/ROADMAP.md missing two-phase MCP item/contract: {token}")

        app_agents = (ROOT / "app" / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("MCP-Ready", app_agents)
        self.assertIn("pywebview", app_agents)


if __name__ == "__main__":
    unittest.main()
