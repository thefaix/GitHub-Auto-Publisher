"""
ghpub.utils.config — Configuration management
"""

import os
import json
from pathlib import Path
from dataclasses import dataclass, field, asdict
from typing import Optional


@dataclass
class Config:
    path: Path = field(default=None, repr=False)

    # API keys (also read from env)
    anthropic_api_key: str = ""
    github_token: str = ""

    # AI model
    model: str = "claude-opus-4-5"

    # Behavior
    auto_push: bool = True
    readme_style: str = "professional"   # professional | minimal | verbose
    changelog_format: str = "keepachangelog"
    pages_theme: str = "auto"            # auto | dark | light | terminal

    # Versioning
    version_files: list = field(default_factory=list)  # e.g. ["package.json", "pyproject.toml"]

    CONFIG_NAME = ".ghpub.json"

    def __post_init__(self):
        # Override with environment variables
        self.anthropic_api_key = (
            self.anthropic_api_key
            or os.environ.get("ANTHROPIC_API_KEY", "")
        )
        self.github_token = (
            self.github_token
            or os.environ.get("GITHUB_TOKEN", "")
            or os.environ.get("GH_TOKEN", "")
        )

    def validate(self):
        if not self.anthropic_api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY not set. Export it or add it to .ghpub.json\n"
                "  Get a key at: https://console.anthropic.com"
            )

    @classmethod
    def load(cls, repo_root: Path) -> "Config":
        cfg_path = repo_root / cls.CONFIG_NAME
        data = {}
        if cfg_path.exists():
            data = json.loads(cfg_path.read_text())
        obj = cls(path=cfg_path, **{k: v for k, v in data.items() if k in cls.__dataclass_fields__})
        obj.validate()
        return obj

    @classmethod
    def init(cls, repo_root: Path) -> "Config":
        cfg_path = repo_root / cls.CONFIG_NAME
        obj = cls(path=cfg_path)
        # Write template (without secrets)
        template = {
            "model": obj.model,
            "auto_push": obj.auto_push,
            "readme_style": obj.readme_style,
            "changelog_format": obj.changelog_format,
            "pages_theme": obj.pages_theme,
            "version_files": obj.version_files,
        }
        cfg_path.write_text(json.dumps(template, indent=2) + "\n")
        return obj
