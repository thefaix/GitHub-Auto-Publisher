#!/usr/bin/env python3
"""
ghpub — AI-powered GitHub repo auto-publisher CLI
"""

import argparse
import sys
import os
from pathlib import Path

from .utils.console import console, print_banner, print_step, print_success, print_error
from .utils.git import GitRepo
from .utils.config import Config
from .generators.readme import ReadmeGenerator
from .generators.changelog import ChangelogGenerator
from .generators.landing import LandingPageGenerator
from .generators.release import ReleasePublisher


def cmd_publish(args):
    """Full publish pipeline: readme + changelog + version + release + pages."""
    repo = GitRepo(args.repo or ".")
    cfg = Config.load(repo.root)

    print_banner()
    console.print(f"[dim]Publishing [bold cyan]{repo.name}[/] from [bold]{repo.root}[/][/dim]\n")

    steps = []
    if not args.skip_readme:
        steps.append(("📄 README", lambda: ReadmeGenerator(cfg).run(repo, force=args.force_readme)))
    if not args.skip_changelog:
        steps.append(("📝 Changelog", lambda: ChangelogGenerator(cfg).run(repo)))
    if not args.skip_release:
        steps.append(("🏷️  Release", lambda: ReleasePublisher(cfg).run(repo, bump=args.bump, dry_run=args.dry_run)))
    if not args.skip_pages:
        steps.append(("🌐 GitHub Pages", lambda: LandingPageGenerator(cfg).run(repo)))

    results = {}
    for name, fn in steps:
        print_step(name)
        try:
            result = fn()
            results[name] = result
            print_success(f"{name} complete")
        except Exception as e:
            print_error(f"{name} failed: {e}")
            if args.strict:
                sys.exit(1)

    console.print("\n[bold green]✅ Publish complete![/bold green]")
    if args.dry_run:
        console.print("[yellow]  (dry run — no changes were pushed)[/yellow]")

    return results


def cmd_readme(args):
    repo = GitRepo(args.repo or ".")
    cfg = Config.load(repo.root)
    print_banner()
    print_step("📄 Generating AI README")
    ReadmeGenerator(cfg).run(repo, force=True)
    print_success("README.md written")


def cmd_changelog(args):
    repo = GitRepo(args.repo or ".")
    cfg = Config.load(repo.root)
    print_banner()
    print_step("📝 Generating AI Changelog")
    ChangelogGenerator(cfg).run(repo)
    print_success("CHANGELOG.md updated")


def cmd_release(args):
    repo = GitRepo(args.repo or ".")
    cfg = Config.load(repo.root)
    print_banner()
    print_step("🏷️  Publishing Release")
    ReleasePublisher(cfg).run(repo, bump=args.bump, dry_run=args.dry_run)
    print_success("Release published")


def cmd_pages(args):
    repo = GitRepo(args.repo or ".")
    cfg = Config.load(repo.root)
    print_banner()
    print_step("🌐 Generating Landing Page")
    LandingPageGenerator(cfg).run(repo)
    print_success("docs/index.html generated")


def cmd_init(args):
    """Initialize ghpub config and GitHub Actions workflow in a repo."""
    repo_path = Path(args.repo or ".").resolve()
    if not (repo_path / ".git").exists():
        print_error("Not a git repository. Run 'git init' first.")
        sys.exit(1)

    print_banner()
    cfg = Config.init(repo_path)
    console.print(f"[green]✅ Config written to [bold]{cfg.path}[/][/green]")

    # Optionally install GitHub Actions workflow
    if not args.no_workflow:
        _install_workflow(repo_path)
        console.print("[green]✅ GitHub Actions workflow installed[/green]")

    console.print("\n[bold]Next steps:[/bold]")
    console.print("  1. Add [cyan]ANTHROPIC_API_KEY[/cyan] to your environment or .env file")
    console.print("  2. Add [cyan]GITHUB_TOKEN[/cyan] (with repo + pages write access)")
    console.print("  3. Run [bold cyan]ghpub publish[/bold cyan]")


def _install_workflow(repo_path: Path):
    wf_dir = repo_path / ".github" / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    workflow_src = Path(__file__).parent.parent.parent / ".github" / "workflows" / "ghpub.yml"
    if workflow_src.exists():
        import shutil
        shutil.copy(workflow_src, wf_dir / "ghpub.yml")


def build_parser():
    parser = argparse.ArgumentParser(
        prog="ghpub",
        description="🚀 AI-powered GitHub repo publisher",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  ghpub publish                    Full pipeline (readme, changelog, release, pages)
  ghpub publish --bump minor       Force minor version bump
  ghpub publish --dry-run          Preview without pushing
  ghpub publish --skip-pages       Skip GitHub Pages generation
  ghpub readme --force             Regenerate README even if one exists
  ghpub changelog                  Update changelog from recent commits
  ghpub release --bump patch       Tag and publish a patch release
  ghpub pages                      Generate and save landing page HTML
  ghpub init                       Set up ghpub in current repo
        """
    )

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--repo", "-r", metavar="PATH", help="Path to git repo (default: .)")

    sub = parser.add_subparsers(dest="command", metavar="COMMAND")

    # publish
    p = sub.add_parser("publish", help="Run full publish pipeline", parents=[common])
    p.add_argument("--bump", choices=["auto", "patch", "minor", "major"], default="auto")
    p.add_argument("--dry-run", action="store_true", help="Preview only, don't push")
    p.add_argument("--force-readme", action="store_true", help="Regenerate README even if exists")
    p.add_argument("--skip-readme", action="store_true")
    p.add_argument("--skip-changelog", action="store_true")
    p.add_argument("--skip-release", action="store_true")
    p.add_argument("--skip-pages", action="store_true")
    p.add_argument("--strict", action="store_true", help="Exit on first error")
    p.set_defaults(func=cmd_publish)

    # readme
    p = sub.add_parser("readme", help="Generate AI README", parents=[common])
    p.add_argument("--force", action="store_true", help="Overwrite existing README")
    p.set_defaults(func=cmd_readme)

    # changelog
    p = sub.add_parser("changelog", help="Generate AI changelog", parents=[common])
    p.set_defaults(func=cmd_changelog)

    # release
    p = sub.add_parser("release", help="Tag and publish a GitHub release", parents=[common])
    p.add_argument("--bump", choices=["auto", "patch", "minor", "major"], default="auto")
    p.add_argument("--dry-run", action="store_true")
    p.set_defaults(func=cmd_release)

    # pages
    p = sub.add_parser("pages", help="Generate GitHub Pages landing page", parents=[common])
    p.set_defaults(func=cmd_pages)

    # init
    p = sub.add_parser("init", help="Initialize ghpub in a repo", parents=[common])
    p.add_argument("--no-workflow", action="store_true", help="Skip GitHub Actions workflow install")
    p.set_defaults(func=cmd_init)

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    if not hasattr(args, "func"):
        parser.print_help()
        sys.exit(0)

    try:
        args.func(args)
    except KeyboardInterrupt:
        console.print("\n[yellow]Aborted.[/yellow]")
        sys.exit(130)
    except Exception as e:
        print_error(str(e))
        if os.environ.get("GHPUB_DEBUG"):
            raise
        sys.exit(1)


if __name__ == "__main__":
    main()
