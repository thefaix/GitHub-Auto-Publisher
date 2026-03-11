# ghpub 🚀

> **AI-powered GitHub repo publisher** — one command to readme, changelog, release, and deploy.

```
ghpub publish
```

That's it. Every push generates a professional README, human-readable changelog,
auto-bumped semantic version, GitHub Release, and a stunning landing page on GitHub Pages.

---

## Install

```bash
pip install ghpub
```

Or from source:

```bash
git clone https://github.com/you/ghpub
pip install -e ./ghpub
```

## Quick Start

```bash
# Set up in your repo (writes .ghpub.json + GitHub Actions workflow)
cd your-project
ghpub init

# Export API keys
export ANTHROPIC_API_KEY=sk-ant-...
export GITHUB_TOKEN=ghp_...

# Run the full pipeline
ghpub publish
```

## Commands

| Command | What it does |
|---------|-------------|
| `ghpub publish` | Full pipeline: readme → changelog → version → release → pages |
| `ghpub readme` | Generate or regenerate README.md using AI |
| `ghpub changelog` | Generate changelog from git commit history |
| `ghpub release` | Bump version, tag, and create GitHub Release |
| `ghpub pages` | Generate and save GitHub Pages landing page |
| `ghpub init` | Initialize config + GitHub Actions workflow |

## Options

```
ghpub publish [OPTIONS]

  --bump {auto,patch,minor,major}   Version bump strategy (default: auto)
  --dry-run                         Preview without pushing anything
  --force-readme                    Regenerate README even if one exists
  --skip-readme                     Skip README generation
  --skip-changelog                  Skip changelog generation
  --skip-release                    Skip tagging and release
  --skip-pages                      Skip GitHub Pages generation
  --repo PATH                       Path to repo (default: current dir)
  --strict                          Exit on first error
```

## How Auto-Versioning Works

`ghpub` follows the [Conventional Commits](https://www.conventionalcommits.org/) spec:

```
feat!: new incompatible API    →  MAJOR  (1.x.x → 2.0.0)
feat: add search               →  MINOR  (1.1.x → 1.2.0)
fix: handle null input         →  PATCH  (1.1.1 → 1.1.2)
```

It reads your git log automatically — no manual versioning needed.

## Configuration

After `ghpub init`, edit `.ghpub.json`:

```json
{
  "model": "claude-opus-4-5",
  "auto_push": true,
  "readme_style": "professional",
  "changelog_format": "keepachangelog",
  "pages_theme": "auto",
  "version_files": []
}
```

| Key | Values | Description |
|-----|--------|-------------|
| `readme_style` | `professional` / `minimal` / `verbose` | Tone for README generation |
| `pages_theme` | `auto` / `dark` / `light` / `terminal` | Landing page aesthetic |
| `auto_push` | `true` / `false` | Auto-push commits and tags |

API keys are read from env — never store them in `.ghpub.json`.

## GitHub Actions (Zero-touch)

After `ghpub init`, a workflow is installed at `.github/workflows/ghpub.yml`.

Add two GitHub secrets:
- `ANTHROPIC_API_KEY`
- (GITHUB_TOKEN is provided automatically)

Enable GitHub Pages: **Settings → Pages → Source: GitHub Actions**

Every push to `main` now auto-publishes. You can also trigger manually with a custom bump type.

## Requirements

- Python 3.11+
- Git
- Anthropic API key ([console.anthropic.com](https://console.anthropic.com))
- GitHub token with `repo` + `pages` write access (for releases and pages)

## Cost

Each full `ghpub publish` run makes ~3 Claude API calls.
Approximate cost: **$0.02–0.08 per run** depending on repo size.

## License

MIT
