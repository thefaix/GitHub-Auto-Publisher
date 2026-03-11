"""
ghpub.generators.release — Version bumping and GitHub release publisher
"""

import re
import json
import subprocess
from pathlib import Path
from typing import Optional

import anthropic

from ..utils.console import console, print_info
from ..utils.config import Config
from ..utils.git import GitRepo


def _parse_version(v: str) -> tuple[int, int, int]:
    v = v.lstrip("v")
    parts = v.split(".")
    try:
        return int(parts[0]), int(parts[1]), int(parts[2])
    except Exception:
        return 0, 0, 0


def _fmt(major, minor, patch) -> str:
    return f"{major}.{minor}.{patch}"


class ReleasePublisher:
    def __init__(self, cfg: Config):
        self.cfg = cfg

    def run(self, repo: GitRepo, bump: str = "auto", dry_run: bool = False) -> str:
        current_tag = repo.last_tag()
        major, minor, patch = _parse_version(current_tag or "0.0.0")

        if bump == "auto":
            bump = self._detect_bump(repo, current_tag)
            print_info(f"Auto-detected bump type: {bump}")

        if bump == "major":
            major, minor, patch = major + 1, 0, 0
        elif bump == "minor":
            major, minor, patch = major, minor + 1, 0
        else:
            major, minor, patch = major, minor, patch + 1

        new_version = _fmt(major, minor, patch)
        print_info(f"Version: {current_tag or '(none)'} → v{new_version}")

        # Update version files
        self._update_version_files(repo.root, new_version)

        # Get release notes
        latest_notes = repo.root / "CHANGELOG_LATEST.md"
        notes = latest_notes.read_text() if latest_notes.exists() else f"Release v{new_version}"

        if dry_run:
            console.print(f"\n[yellow][dry-run] Would create release v{new_version}[/yellow]")
            console.print(f"[dim]{notes[:400]}...[/dim]")
            return new_version

        # Commit version file changes
        changed = self._version_file_paths(repo.root)
        if changed:
            repo.commit_and_push(
                [str(p.relative_to(repo.root)) for p in changed],
                f"chore: bump version to v{new_version} [skip ci]"
            )

        # Tag and push
        repo.tag(new_version, f"Release v{new_version}")
        repo.push_tag(new_version)
        print_info(f"Tagged: v{new_version}")

        # GitHub Release via API
        gh_repo = repo.github_repo
        if gh_repo and self.cfg.github_token:
            self._create_github_release(gh_repo, new_version, notes)
        else:
            print_info("No GITHUB_TOKEN — skipping GitHub Release API call (tag still created)")

        return new_version

    def _detect_bump(self, repo: GitRepo, since_ref: Optional[str]) -> str:
        commits = repo.commits_since(since_ref=since_ref)
        subjects = [c.subject.lower() for c in commits]
        bodies = [c.body.lower() for c in commits]

        for s, b in zip(subjects, bodies):
            if "breaking change" in b or s.startswith("feat!") or "!:" in s:
                return "major"
        for s in subjects:
            if s.startswith("feat") or s.startswith("feature"):
                return "minor"
        return "patch"

    def _version_file_paths(self, root: Path) -> list[Path]:
        candidates = ["package.json", "pyproject.toml", "VERSION", "version.txt"]
        return [root / f for f in candidates if (root / f).exists()]

    def _update_version_files(self, root: Path, version: str):
        pkg = root / "package.json"
        if pkg.exists():
            try:
                data = json.loads(pkg.read_text())
                data["version"] = version
                pkg.write_text(json.dumps(data, indent=2) + "\n")
                print_info(f"Updated package.json → {version}")
            except Exception:
                pass

        ppt = root / "pyproject.toml"
        if ppt.exists():
            content = ppt.read_text()
            updated = re.sub(r'(version\s*=\s*")[^"]+(")', rf'\g<1>{version}\2', content)
            if updated != content:
                ppt.write_text(updated)
                print_info(f"Updated pyproject.toml → {version}")

        vf = root / "VERSION"
        if vf.exists():
            vf.write_text(version + "\n")
            print_info(f"Updated VERSION → {version}")

    def _create_github_release(self, gh_repo: str, version: str, notes: str):
        import urllib.request
        import urllib.error

        url = f"https://api.github.com/repos/{gh_repo}/releases"
        payload = json.dumps({
            "tag_name": f"v{version}",
            "name": f"🚀 v{version}",
            "body": notes,
            "draft": False,
            "prerelease": False,
        }).encode()

        req = urllib.request.Request(
            url,
            data=payload,
            headers={
                "Authorization": f"Bearer {self.cfg.github_token}",
                "Accept": "application/vnd.github+json",
                "Content-Type": "application/json",
                "X-GitHub-Api-Version": "2022-11-28",
            },
            method="POST"
        )
        try:
            with urllib.request.urlopen(req) as resp:
                data = json.loads(resp.read())
                print_info(f"GitHub Release created: {data.get('html_url', '')}")
        except urllib.error.HTTPError as e:
            body = e.read().decode()
            raise RuntimeError(f"GitHub API error {e.code}: {body}") from e
