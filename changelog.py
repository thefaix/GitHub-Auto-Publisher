"""
ghpub.generators.changelog — AI-powered changelog generator
"""

from datetime import date
from pathlib import Path

import anthropic

from ..utils.console import print_info
from ..utils.config import Config
from ..utils.git import GitRepo


class ChangelogGenerator:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.client = anthropic.Anthropic(api_key=cfg.anthropic_api_key)

    def run(self, repo: GitRepo, version: str = None) -> tuple[Path, str]:
        last_tag = repo.last_tag()
        commits = repo.commits_since(since_ref=last_tag)
        file_stat = repo.file_stat(since_ref=last_tag)

        print_info(f"Found {len(commits)} commits since {last_tag or 'beginning'}")

        if not commits:
            print_info("No commits to document — skipping")
            return repo.root / "CHANGELOG.md", ""

        version = version or "unreleased"
        print_info("Calling Claude API...")
        entry = self._generate(commits, file_stat, version)

        changelog_path = repo.root / "CHANGELOG.md"
        latest_path = repo.root / "CHANGELOG_LATEST.md"

        self._prepend(changelog_path, entry)
        latest_path.write_text(entry, encoding="utf-8")

        print_info(f"Updated: {changelog_path.name}")
        return changelog_path, entry

    def _generate(self, commits, file_stat: str, version: str) -> str:
        commit_lines = "\n".join(
            f"- [{c.hash}] {c.subject}" + (f"\n  {c.body}" if c.body else "")
            for c in commits
        )

        prompt = f"""You are a technical writer producing a changelog entry.

Version: {version}
Date: {date.today().isoformat()}

Commits:
{commit_lines}

File changes summary:
{file_stat}

Produce a changelog entry in Keep a Changelog format. Use only the sections that apply:

## [{version}] - {date.today().isoformat()}

### 🚀 Added
### 🔄 Changed
### 🐛 Fixed
### ⚡ Performance
### 🔒 Security
### 🗑️ Removed
### 📦 Dependencies

Rules:
- Each bullet must explain the USER BENEFIT, not just what changed in code
- Group related commits; don't list every commit individually
- Omit CI, formatting, and trivial commits
- Be specific (mention feature names, not just "improved X")
- Output ONLY the markdown entry starting with ## [{version}]"""

        msg = self.client.messages.create(
            model=self.cfg.model,
            max_tokens=1500,
            messages=[{"role": "user", "content": prompt}]
        )
        return msg.content[0].text.strip()

    def _prepend(self, path: Path, entry: str):
        header = (
            "# Changelog\n\n"
            "All notable changes to this project will be documented here.\n\n"
            "Format: [Keep a Changelog](https://keepachangelog.com/) · "
            "[Semantic Versioning](https://semver.org/)\n\n"
        )
        if path.exists():
            existing = path.read_text()
            if existing.startswith("# Changelog"):
                idx = existing.find("\n## ")
                existing = existing[idx:].strip() if idx != -1 else existing
            updated = header + entry + "\n\n" + existing
        else:
            updated = header + entry
        path.write_text(updated, encoding="utf-8")
