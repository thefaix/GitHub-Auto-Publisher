"""
ghpub.generators.landing — AI-powered GitHub Pages landing page generator
"""

from pathlib import Path

import anthropic

from ..utils.console import print_info
from ..utils.config import Config
from ..utils.git import GitRepo


class LandingPageGenerator:
    def __init__(self, cfg: Config):
        self.cfg = cfg
        self.client = anthropic.Anthropic(api_key=cfg.anthropic_api_key)

    def run(self, repo: GitRepo) -> Path:
        docs_dir = repo.root / "docs"
        docs_dir.mkdir(exist_ok=True)

        readme = self._read(repo.root / "README.md", limit=4000)
        changelog = self._read(repo.root / "CHANGELOG_LATEST.md", limit=1500)
        version_tag = repo.last_tag() or "1.0.0"
        gh_url = f"https://github.com/{repo.github_repo}" if repo.github_repo else "#"

        print_info("Calling Claude API for landing page design...")
        html = self._generate(repo.name, readme, changelog, version_tag, gh_url)

        out = docs_dir / "index.html"
        out.write_text(html, encoding="utf-8")

        # GitHub Pages config
        (docs_dir / "_config.yml").write_text(
            f"title: {repo.name}\ndescription: Auto-published by ghpub\n"
        )

        gh_pages_url = (
            f"https://{repo.github_repo.split('/')[0]}.github.io/{repo.name}/"
            if repo.github_repo else "docs/index.html"
        )
        print_info(f"Landing page → {out.relative_to(repo.root)}")
        print_info(f"Will deploy to: {gh_pages_url}")
        return out

    def _read(self, path: Path, limit: int = 3000) -> str:
        if path.exists():
            return path.read_text(encoding="utf-8", errors="ignore")[:limit]
        return ""

    def _generate(self, name: str, readme: str, changelog: str, version: str, gh_url: str) -> str:
        theme_hint = {
            "dark": "dramatic dark theme, neon accents",
            "light": "clean light theme, subtle shadows",
            "terminal": "terminal/hacker aesthetic, green on black, monospace",
            "auto": "choose a theme that fits the project's personality",
        }.get(self.cfg.pages_theme, "auto")

        prompt = f"""Create a stunning, production-quality GitHub Pages landing page as a single HTML file.

Project: {name}
GitHub URL: {gh_url}
Version: {version}
Theme direction: {theme_hint}

README:
{readme}

Recent changelog:
{changelog}

Requirements:
1. Single HTML file — all CSS and JS inline, no external deps except ONE Google Fonts import
2. Hero: animated project name, punchy tagline, star/clone CTA buttons
3. Feature cards with SVG icons or emoji (infer features from README)
4. Code block showing installation/quick-start (dark terminal style)
5. Changelog section showing latest release notes
6. Stats/badges row (version badge, language, license)
7. Smooth scroll + reveal-on-scroll animations (CSS only preferred)
8. Fully responsive (mobile-first)
9. Footer with GitHub link and "Built with ghpub" credit

Design mandates:
- BOLD aesthetic choice — not generic. Pick one: brutalist, editorial, glassmorphism, terminal-retro, art-deco, etc.
- Custom font pairing (display + body) from Google Fonts
- CSS custom properties for theming
- Micro-interactions on hover (transform, shadow, color transitions)
- Background: gradient mesh, noise texture, or geometric pattern — NOT flat solid color
- Make it memorable — something a dev would screenshot and share

Output ONLY the complete HTML starting with <!DOCTYPE html>"""

        msg = self.client.messages.create(
            model=self.cfg.model,
            max_tokens=8192,
            messages=[{"role": "user", "content": prompt}]
        )

        html = msg.content[0].text.strip()
        # Strip accidental markdown fences
        if html.startswith("```"):
            html = "\n".join(html.split("\n")[1:])
            if html.rstrip().endswith("```"):
                html = html.rstrip()[:-3]
        return html.strip()
