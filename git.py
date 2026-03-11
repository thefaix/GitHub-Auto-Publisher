"""
ghpub.utils.git — Git repo introspection helpers
"""

import subprocess
import re
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Commit:
    hash: str
    subject: str
    body: str
    author: str


@dataclass
class GitRepo:
    path: str | Path

    def __post_init__(self):
        self.root = Path(self.path).resolve()
        if not (self.root / ".git").exists():
            raise ValueError(f"Not a git repository: {self.root}")

    @property
    def name(self) -> str:
        return self.root.name

    @property
    def remote_url(self) -> Optional[str]:
        try:
            return self._run(["git", "remote", "get-url", "origin"]).strip()
        except Exception:
            return None

    @property
    def github_repo(self) -> Optional[str]:
        """Returns 'owner/repo' if remote is GitHub."""
        url = self.remote_url
        if not url:
            return None
        # SSH: git@github.com:owner/repo.git
        m = re.search(r"github\.com[:/](.+?)(?:\.git)?$", url)
        return m.group(1) if m else None

    @property
    def default_branch(self) -> str:
        try:
            result = self._run(["git", "rev-parse", "--abbrev-ref", "HEAD"]).strip()
            return result or "main"
        except Exception:
            return "main"

    def last_tag(self) -> Optional[str]:
        try:
            return self._run(["git", "describe", "--tags", "--abbrev=0"]).strip()
        except Exception:
            return None

    def commits_since(self, since_ref: Optional[str] = None, max_count: int = 80) -> list[Commit]:
        if since_ref:
            rev_range = f"{since_ref}..HEAD"
        else:
            rev_range = f"HEAD~{max_count}..HEAD"

        try:
            out = self._run([
                "git", "log", rev_range,
                "--pretty=format:COMMIT_START%H|%s|%b|%an",
                "--no-merges"
            ])
        except Exception:
            return []

        commits = []
        for block in out.split("COMMIT_START"):
            block = block.strip()
            if not block:
                continue
            parts = block.split("|", 3)
            commits.append(Commit(
                hash=parts[0][:8] if len(parts) > 0 else "",
                subject=parts[1].strip() if len(parts) > 1 else "",
                body=parts[2].strip() if len(parts) > 2 else "",
                author=parts[3].strip() if len(parts) > 3 else "",
            ))
        return commits

    def changed_files(self, since_ref: Optional[str] = None) -> list[str]:
        try:
            ref = since_ref or "HEAD~1"
            out = self._run(["git", "diff", "--name-only", ref, "HEAD"])
            return [f.strip() for f in out.splitlines() if f.strip()]
        except Exception:
            return []

    def file_stat(self, since_ref: Optional[str] = None) -> str:
        try:
            ref = since_ref or "HEAD~5"
            return self._run(["git", "diff", "--stat", ref, "HEAD"])[:1200]
        except Exception:
            return ""

    def tag(self, version: str, message: str):
        self._run(["git", "tag", "-a", f"v{version}", "-m", message])

    def push_tag(self, version: str):
        self._run(["git", "push", "origin", f"v{version}"])

    def commit_and_push(self, files: list[str], message: str):
        self._run(["git", "add"] + files)
        try:
            self._run(["git", "diff", "--staged", "--quiet"])
            return  # nothing staged
        except subprocess.CalledProcessError:
            pass  # there are staged changes, proceed
        self._run(["git", "-c", "user.name=ghpub", "-c",
                   "user.email=ghpub@users.noreply.github.com",
                   "commit", "-m", message])
        self._run(["git", "push"])

    def _run(self, cmd: list[str]) -> str:
        result = subprocess.run(
            cmd, cwd=self.root, capture_output=True, text=True, check=True
        )
        return result.stdout
