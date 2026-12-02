"""MCP tools for signing in: ``login``, ``whoami`` and ``logout``."""

from __future__ import annotations

import json
import webbrowser
from typing import TYPE_CHECKING, Optional

import httpx

from ..auth import LoginError, PendingLogin, poll_login, start_login
from ..config import accounts_url, clear_credentials, load_credentials, save_credentials

if TYPE_CHECKING:
    from mcp.server.fastmcp import FastMCP

# How long one `login` call waits for the browser approval before handing control back to the agent.
_WAIT_S = 45.0


def register_auth_tools(mcp: "FastMCP") -> None:
    pending: dict[str, Optional[PendingLogin]] = {"login": None}

    def _out(**data: object) -> str:
        return json.dumps(data, ensure_ascii=False)

    @mcp.tool()
    def login(restart: bool = False) -> str:
        """Log in to Plurity through the browser. No password or API key is typed into the chat.

        Call it once: it returns a link and a code. Show both to the user, who opens the link, signs in, picks the
        organization and clicks Approve. Then call ``login`` again; it waits for the approval and stores the key.

        Args:
            restart: Throw away a login in progress (or the stored login) and start over, e.g. to switch organization.
        """
        import os

        if os.environ.get("PLURITY_API_KEY", "").strip():
            return _out(status="configured", message="PLURITY_API_KEY is set, so no login is needed. Unset it to use the browser login.")
        stored = load_credentials()
        if stored and not restart:
            return _out(status="logged_in", organization=stored.org_name, message="Already logged in. Use restart=true to log in again.")

        current = pending["login"]
        if current is not None and not restart:
            try:
                creds = poll_login(current, accounts_url(), wait_s=_WAIT_S)
            except LoginError as exc:
                pending["login"] = None
                return _out(status="failed", message=str(exc))
            if creds is None:
                return _out(
                    status="waiting",
                    user_code=current.user_code,
                    verification_uri_complete=current.verification_uri_complete,
                    message="Still waiting for the approval in the browser. Ask the user to open the link and approve, then call login again.",
                )
            pending["login"] = None
            save_credentials(creds)
            return _out(status="logged_in", organization=creds.org_name, message=f"Logged in to {creds.org_name}. You can use the Plurity tools now.")

        try:
            started = start_login(accounts_url())
        except LoginError as exc:
            return _out(status="failed", message=str(exc))
        pending["login"] = started
        opened = False
        try:  # Best effort: on a remote or headless machine this simply returns False.
            opened = webbrowser.open(started.verification_uri_complete)
        except Exception:
            pass
        return _out(
            status="approval_needed",
            user_code=started.user_code,
            verification_uri_complete=started.verification_uri_complete,
            browser_opened=opened,
            message=(
                f"Ask the user to open {started.verification_uri_complete} (code {started.user_code}), sign in, choose the "
                "organization and click Approve. They should only approve a request they started themselves. "
                "Then call login again to finish."
            ),
        )

    @mcp.tool()
    def whoami() -> str:
        """Show which organization the stored login belongs to and whether the key is still valid."""
        creds = load_credentials()
        if creds is None:
            return _out(logged_in=False, message="Not logged in. Call `login`.")
        try:
            response = httpx.post(f"{accounts_url()}/api/v1/validate-key", json={"key": creds.api_key}, timeout=15.0)
        except httpx.HTTPError as exc:
            return _out(logged_in=True, valid=None, organization=creds.org_name, message=f"Could not verify the key: {exc}")
        if response.status_code == 401:
            return _out(logged_in=True, valid=False, organization=creds.org_name, message="The key was revoked or is invalid. Call `login` with restart=true.")
        body = response.json() if response.content else {}
        return _out(logged_in=True, valid=response.is_success, organization=creds.org_name, organization_id=body.get("org_id") or creds.org_id, scopes=body.get("scopes"))

    @mcp.tool()
    def logout() -> str:
        """Forget the stored login on this machine. The key itself stays valid until it is revoked on account.plurity.ai (API keys)."""
        removed = clear_credentials()
        return _out(
            logged_out=removed,
            message=("Logged out on this machine. To invalidate the key, revoke it on the API keys page at account.plurity.ai." if removed else "There was no stored login."),
        )
