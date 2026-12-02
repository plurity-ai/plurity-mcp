"""Device login against plurity-accounts (RFC 8628 style).

``start_login`` asks accounts for a code, the user approves it in the browser and picks the organization, and
``poll_login`` collects the API key. The plugin never sees a password.
"""

from __future__ import annotations

import socket
import time
from dataclasses import dataclass
from typing import Any, Callable, Optional

import httpx

from .config import Credentials


class LoginError(Exception):
    """The login cannot succeed (denied, expired, or the server refused). The message is safe to show."""


@dataclass(frozen=True, slots=True)
class PendingLogin:
    device_code: str
    user_code: str
    verification_uri: str
    verification_uri_complete: str
    interval: float
    expires_at: float  # time.monotonic()


def default_client_name() -> str:
    try:
        return f"Plurity plugin on {socket.gethostname()}"
    except OSError:
        return "Plurity plugin"


def start_login(
    accounts_url: str,
    client_name: Optional[str] = None,
    post: Callable[..., httpx.Response] = httpx.post,
    now: Callable[[], float] = time.monotonic,
) -> PendingLogin:
    try:
        response = post(f"{accounts_url}/api/v1/device/code", json={"client_name": client_name or default_client_name()}, timeout=15.0)
    except httpx.HTTPError as exc:
        raise LoginError(f"Could not reach {accounts_url}: {exc}") from exc
    if response.status_code == 429:
        raise LoginError("Too many login attempts. Try again in a while.")
    if not response.is_success:
        raise LoginError(f"The login service answered HTTP {response.status_code}.")
    body: dict[str, Any] = response.json()
    return PendingLogin(
        device_code=body["device_code"],
        user_code=body["user_code"],
        verification_uri=body["verification_uri"],
        verification_uri_complete=body["verification_uri_complete"],
        interval=float(body.get("interval", 5)),
        expires_at=now() + float(body.get("expires_in", 600)),
    )


def poll_login(
    pending: PendingLogin,
    accounts_url: str,
    wait_s: float,
    post: Callable[..., httpx.Response] = httpx.post,
    sleep: Callable[[float], None] = time.sleep,
    now: Callable[[], float] = time.monotonic,
) -> Optional[Credentials]:
    """Polls until approved (returns the credentials), refused or expired (raises), or ``wait_s`` has passed (None)."""
    deadline = now() + wait_s
    interval = pending.interval
    while True:
        if now() >= pending.expires_at:
            raise LoginError("The login request expired. Call `login` again for a new code.")
        try:
            response = post(f"{accounts_url}/api/v1/device/token", json={"device_code": pending.device_code}, timeout=15.0)
        except httpx.HTTPError as exc:
            raise LoginError(f"Could not reach {accounts_url}: {exc}") from exc
        body: dict[str, Any] = response.json() if response.content else {}

        if response.is_success and body.get("access_token"):
            return Credentials(api_key=body["access_token"], org_id=body.get("org_id"), org_name=body.get("org_name"), org_slug=body.get("org_slug"))
        error = body.get("error")
        if error == "authorization_pending":
            pass
        elif error == "slow_down":
            interval = float(body.get("interval", interval + 5))
        elif error == "access_denied":
            raise LoginError(body.get("error_description") or "The request was denied in the browser.")
        elif error == "expired_token":
            raise LoginError("The login request expired. Call `login` again for a new code.")
        else:
            raise LoginError(f"The login failed ({error or f'HTTP {response.status_code}'}). Call `login` again.")

        if now() + interval > deadline:
            return None
        sleep(interval)
