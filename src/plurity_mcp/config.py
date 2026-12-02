"""Configuration and stored credentials for plurity-mcp.

Resolved on every call, never at startup, so a login takes effect without restarting the MCP client and the server
can start (and offer the ``login`` tool) before any key exists.

API key, highest priority first:
1. ``PLURITY_API_KEY`` environment variable
2. ``~/.config/plurity/credentials.json`` (written by ``login``, mode 0600)
3. ``[mcp] api_key`` in ``~/.config/plurity/config.toml`` (older setups)

URLs: ``PLURITY_ACCOUNTS_URL`` / ``PLURITY_TOLL_URL``, then config.toml, then the defaults.
"""

from __future__ import annotations

import json
import os
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

_DEFAULT_ACCOUNTS_URL = "https://account.plurity.ai"
_DEFAULT_TOLL_URL = "https://toll.plurity.ai"


def _config_dir() -> Path:
    return Path(os.environ.get("PLURITY_CONFIG_DIR") or Path.home() / ".config" / "plurity")


class NotLoggedInError(RuntimeError):
    """No API key is available. The message tells the user (or the agent) what to do."""

    def __init__(self) -> None:
        super().__init__("Not logged in to Plurity. Call the `login` tool and approve the request in your browser.")


@dataclass(frozen=True, slots=True)
class Credentials:
    api_key: str
    org_id: Optional[str] = None
    org_name: Optional[str] = None
    org_slug: Optional[str] = None


@dataclass(frozen=True, slots=True)
class ServiceConfig:
    base_url: str


def _load_toml() -> dict:
    path = _config_dir() / "config.toml"
    if not path.exists():
        return {}
    with path.open("rb") as fh:
        return tomllib.load(fh).get("mcp", {})


def accounts_url() -> str:
    return (os.environ.get("PLURITY_ACCOUNTS_URL", "").strip() or _load_toml().get("accounts_url", "").strip() or _DEFAULT_ACCOUNTS_URL).rstrip("/")


def toll_url() -> str:
    return (os.environ.get("PLURITY_TOLL_URL", "").strip() or _load_toml().get("toll_base_url", "").strip() or _DEFAULT_TOLL_URL).rstrip("/")


def load_credentials() -> Optional[Credentials]:
    """The key to use, or None if the user has not logged in."""
    env_key = os.environ.get("PLURITY_API_KEY", "").strip()
    if env_key:
        return Credentials(api_key=env_key)
    path = _config_dir() / "credentials.json"
    if path.exists():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data.get("api_key"), str) and data["api_key"]:
                return Credentials(**{k: data.get(k) for k in ("api_key", "org_id", "org_name", "org_slug")})
        except (OSError, ValueError, TypeError):
            pass
    legacy = _load_toml().get("api_key", "").strip()
    return Credentials(api_key=legacy) if legacy else None


def save_credentials(creds: Credentials) -> Path:
    """Store the key where only the current user can read it."""
    directory = _config_dir()
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "credentials.json"
    # Create with 0600 from the start, so the key is never readable by others, even briefly.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump(asdict(creds), fh)
    os.chmod(path, 0o600)
    return path


def clear_credentials() -> bool:
    """Forget the stored login. Returns False if there was none. Does not touch PLURITY_API_KEY."""
    path = _config_dir() / "credentials.json"
    if not path.exists():
        return False
    path.unlink()
    return True


class PlurityMCPConfig:
    """What the tools read. Every access resolves afresh, so it always reflects the latest login."""

    @property
    def api_key(self) -> str:
        creds = load_credentials()
        if creds is None:
            raise NotLoggedInError()
        return creds.api_key

    @property
    def toll(self) -> ServiceConfig:
        return ServiceConfig(base_url=toll_url())

    @property
    def accounts_url(self) -> str:
        return accounts_url()


def get_config() -> PlurityMCPConfig:
    return PlurityMCPConfig()
