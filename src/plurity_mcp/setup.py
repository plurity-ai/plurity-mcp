"""Log in from a terminal, without an MCP client.

Run with:
    plurity-mcp-setup
"""

from __future__ import annotations

import sys
import webbrowser

from .auth import LoginError, poll_login, start_login
from .config import accounts_url, save_credentials

_CLAUDE_DESKTOP_EXAMPLE = """\
{
  "mcpServers": {
    "plurity": {
      "command": "uvx",
      "args": ["plurity-mcp"]
    }
  }
}"""


def main() -> None:
    print("\nPlurity MCP: log in\n" + "-" * 35)
    try:
        pending = start_login(accounts_url())
    except LoginError as exc:
        print(f"Error: {exc}")
        sys.exit(1)

    print(f"\nOpen this link, sign in, choose the organization and click Approve:\n\n  {pending.verification_uri_complete}\n")
    print(f"The code on the page must be:  {pending.user_code}")
    print("Only approve a request you started yourself.\n")
    try:
        webbrowser.open(pending.verification_uri_complete)
    except Exception:
        pass

    print("Waiting for approval (Ctrl+C to cancel)...", flush=True)
    try:
        creds = None
        while creds is None:
            creds = poll_login(pending, accounts_url(), wait_s=30.0)
    except LoginError as exc:
        print(f"\nError: {exc}")
        sys.exit(1)
    except KeyboardInterrupt:
        print("\nCancelled.")
        sys.exit(1)

    path = save_credentials(creds)
    print(f"\nLogged in to {creds.org_name}. Saved to {path}")
    print("\nAdd the server to your MCP client, for example Claude Desktop")
    print("(~/Library/Application Support/Claude/claude_desktop_config.json):\n")
    for line in _CLAUDE_DESKTOP_EXAMPLE.splitlines():
        print(f"  {line}")
    print("\nDone!")
