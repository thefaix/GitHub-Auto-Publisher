"""
ghpub.generators.readme — AI-powered README generator
"""

import os
import json
from pathlib import Path
from typing import Optional

import anthropic

from ..utils.console import console, print_info
from ..utils.config import Config
from ..utils.git import GitRepo


IGNORE_DIRS = {
    ".git", "node_modules", "__pycache__", ".venv", "venv",
    "dist", "build", ".next", ".nuxt", "coverage", ".tox", ".eggs"
}

EXT_LANG = {
    ".py": "Python", ".js": "JavaScript", ".ts": "TypeScript",
    ".go": "Go", ".rs": "Rust", ".java": "Java", ".rb": "Ruby",
    ".cpp": "C++", ".c": "C", ".cs": "C#", ".php": "PHP",
    ".swift": "Swift", ".kt": "Kotlin", ".sh": "Shell",
    ".r": "R", ".jl": "Julia", ".ex": "Elixir", ".hs": "Haskell",
}


class ReadmeGenerator:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.client = anthropic.Anthropic(api_key=cfg.anthropic_api_key)

    def run(self, repo: GitRepo, force: bool = False) -> Path:
        readme_path = repo.root / "README.md"

        if readme_path.exists() and not force:
            content = readme_path.read_text()
            if len(content) > 300 and "your project" not in content.lower():
                print_info("README exists and looks complete (use --force to regenerate)")
                return readme_path

        print_info("Scanning repository structure...")
        scan = self._scan(repo.root)
        print_info(f"Detected: {', '.join(scan['languages']) or 'unknown'} | {len(scan['files'])} files")

        print_info("Calling Claude API...")
        readme = self._generate(scan, repo)

        readme_path.write_text(readme, encoding="utf-8")
        print_info(f"Written: {readme_path.relative_to(repo.root)}")
        return readme_path

    def _scan(self, root: Path) -> dict:
        data = {
            "files": [], "languages": set(), "snippets": {},
            "has_tests": False, "has_docker": False, "has_ci": False,
            "deps": {}, "entry_points": [], "meta": {}
        }

        for path in root.rglob("*"):
            if any(part in IGNORE_DIRS for part in path.parts):
                continue
            rel = str(path.relative_to(root))
            if path.is_file():
                data["files"].append(rel)
                ext = path.suffix.lower()
                if ext in EXT_LANG:
                    data["languages"].add(EXT_LANG[ext])
                if "test" in path.name.lower() or "spec" in path.name.lower():
                    data["has_tests"] = True
                if path.name in ("Dockerfile", "docker-compose.yml", "docker-compose.yaml"):
                    data["has_docker"] = True
                if ".github/workflows" in rel:
                    data["has_ci"] = True
                if path.name in ("main.py", "app.py", "index.js", "index.ts", "main.go",
                                  "main.rs", "cmd/main.go", "src/main.rs"):
                    data["entry_points"].append(rel)
                    try:
                        data["snippets"][rel] = path.read_text(errors="ignore")[:1200]
                    except Exception:
                        pass

        # Parse package files
        pkg = root / "package.json"
        if pkg.exists():
            try:
                d = json.loads(pkg.read_text())
                data["meta"] = {"name": d.get("name", ""), "description": d.get("description", ""), "version": d.get("version", "")}
                data["deps"]["npm"] = list((d.get("dependencies") or {}).keys())[:12]
            except Exception:
                pass

        reqs = root / "requirements.txt"
        if reqs.exists():
            data["deps"]["pip"] = [
                r.split("==")[0].split(">=")[0].strip()
                for r in reqs.read_text().splitlines()
                if r and not r.startswith("#")
            ][:12]

        gomod = root / "go.mod"
        if gomod.exists():
            data["languages"].add("Go")

        data["languages"] = sorted(data["languages"])
        data["files"] = data["files"][:60]
        return data

    def _generate(self, scan: dict, repo: GitRepo) -> str:
        style_hints = {
            "professional": "formal, comprehensive, developer-focused",
            "minimal": "clean, concise, show don't tell",
            "verbose": "detailed, tutorial-style, beginner-friendly",
        }
        style = style_hints.get(self.cfg.readme_style, "professional")

        prompt = f"""You are an expert technical writer. Generate a complete, polished README.md.

Style: {style}
Project name: {scan['meta'].get('name') or repo.name}
Description: {scan['meta'].get('description', '')}
Languages: {', '.join(scan['languages']) or 'unknown'}
File structure (sample): {json.dumps(scan['files'][:40])}
Entry points: {scan['entry_points']}
Dependencies: {json.dumps(scan['deps'])}
Has tests: {scan['has_tests']}
Has Docker: {scan['has_docker']}
Has CI: {scan['has_ci']}

Key source files:
{json.dumps(scan['snippets'], indent=2)[:3000]}

GitHub URL: {repo.github_repo and f'https://github.com/{repo.github_repo}' or 'N/A'}

Write the README with these sections (omit irrelevant ones):
1. Title with emoji + punchy one-line tagline
2. Badges row (build, version, license, language — use shields.io format)
3. Short description (2–3 sentences max)
4. Key Features (emoji bullets)
5. Installation (exact shell commands)
6. Usage with realistic code examples
7. Configuration (if config files detected)
8. Testing (if tests detected)
9. Docker (if Docker detected)
10. Contributing
11. License

Rules:
- Use GitHub-Flavored Markdown
- Code blocks with language tags
- No placeholder text — infer everything from the actual files
- Make the tagline memorable and specific to what this project does
- Output ONLY the markdown, no preamble"""

        msg = self.client.messages.create(
            model=self.cfg.model,
            max_tokens=4096,
            messages=[{"role": "user", "content": prompt}]
        )
        return msg.content[0].text.strip()
