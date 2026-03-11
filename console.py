"""
ghpub.utils.console — Rich terminal output helpers
"""

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

console = Console()


def print_banner():
    title = Text()
    title.append("  gh", style="bold white")
    title.append("pub", style="bold cyan")
    title.append("  ", style="")
    title.append("AI-powered GitHub Publisher", style="dim white")

    console.print(Panel(title, border_style="cyan", padding=(0, 2)))
    console.print()


def print_step(label: str):
    console.print(f"[bold white]→[/] [bold]{label}[/bold] [dim]...[/dim]")


def print_success(msg: str):
    console.print(f"  [bold green]✓[/bold green] [green]{msg}[/green]")


def print_error(msg: str):
    console.print(f"  [bold red]✗[/bold red] [red]{msg}[/red]")


def print_info(msg: str):
    console.print(f"  [dim]{msg}[/dim]")
