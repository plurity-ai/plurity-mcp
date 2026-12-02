"""MCP tools for hosted sites: pages (files), publishing and custom domains."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, Optional

from ..client import PlurityAPIError, TollClient
from ..config import NotLoggedInError

if TYPE_CHECKING:
    from mcp.server.fastmcp import FastMCP
    from ..config import PlurityMCPConfig


def dns_instructions(domain: dict[str, Any]) -> Optional[str]:
    """Plain-language steps for the DNS records of a domain that is not connected yet."""
    if domain.get("status") == "active":
        return None
    hostname = domain.get("hostname", "the domain")
    records = domain.get("dns_records") or []
    lines = [f"Add these DNS records at the provider that manages the DNS of {hostname} (usually where the domain was bought):"]
    for r in records:
        purpose = f" ({r['purpose']})" if r.get("purpose") else ""
        lines.append(f"- {r.get('type')}  name: {r.get('name')}  value: {r.get('value')}{purpose}")
    lines.append(
        "Many DNS providers want the name relative to the zone, e.g. `www` instead of `www.example.com`, and some add the zone themselves."
    )
    if hostname.count(".") == 1:
        lines.append(
            f"{hostname} is a root (apex) domain. Most providers don't allow a CNAME there. Use `www.{hostname}` instead, or the "
            "provider's ALIAS / ANAME / CNAME-flattening feature, and forward the root to www."
        )
    lines.append(
        "Then call check_site_domain. It becomes active, usually within a few minutes, once the records are visible and the "
        "certificate is issued. If you have access to the user's DNS provider (API, CLI or another tool), you can add the records "
        "yourself, but tell the user exactly what you will add and get their go-ahead first."
    )
    return "\n".join(lines)


def register_site_tools(mcp: "FastMCP", config: "PlurityMCPConfig") -> None:
    def _call(fn):
        try:
            with TollClient(api_key=config.api_key, base_url=config.toll.base_url) as c:
                return json.dumps(fn(c), ensure_ascii=False)
        except NotLoggedInError as exc:
            return json.dumps({"error": str(exc)})
        except PlurityAPIError as exc:
            return json.dumps({"error": str(exc)})
        except Exception as exc:
            return json.dumps({"error": f"Unexpected error: {exc}"})

    def _with_instructions(domain: dict[str, Any]) -> dict[str, Any]:
        text = dns_instructions(domain)
        return {**domain, "setup_instructions": text} if text else domain

    # ------------------------------------------------------------------
    # Pages and files
    # ------------------------------------------------------------------

    @mcp.tool()
    def list_site_files(site_id: str) -> str:
        """List the files (pages, stylesheets, images) of a hosted site's live version.

        Returns ``version`` (pass it as ``base_version`` to ``set_site_files`` so a concurrent publish is never undone)
        and ``files``: ``path``, ``contentType``, ``size`` and, for HTML, the page ``title``.
        """
        return _call(lambda c: c.list_files(site_id))

    @mcp.tool()
    def get_site_file(site_id: str, path: str) -> str:
        """Read one file of a hosted site, e.g. ``/index.html``. Text comes back as ``content``, binary files as ``base64``."""
        return _call(lambda c: c.get_file(site_id, path))

    @mcp.tool()
    def set_site_files(
        site_id: str,
        files: Optional[dict[str, Any]] = None,
        delete: Optional[list[str]] = None,
        base_version: Optional[str] = None,
    ) -> str:
        """Add, replace or remove pages and other files of a hosted site. Everything else stays as it is.

        This is the tool for adding a campaign landing page, changing the stylesheet or deleting a page.

        Args:
            site_id: The site UUID.
            files: Files to add or replace, path → content. Paths start with ``/`` (``/spring.html`` is served at
                ``/spring``). Content is the text itself, or ``{"base64": "..."}`` for images and other binary files.
                ``/index.html`` is the home page; ``/plurity-pages.css`` overrides the default styling of the media
                center and question pages.
            delete: Paths to remove, e.g. ``["/old.html"]``.
            base_version: The ``version`` from ``list_site_files``. If the site was published since, the call is refused
                instead of undoing that publish: list the files again and retry.

        Returns the new ``version`` and the public ``urls`` of the pages.
        """
        return _call(lambda c: c.patch_files(site_id, set=files, delete=delete, base_version=base_version))

    @mcp.tool()
    def publish_site(site_id: str, files: dict[str, Any]) -> str:
        """Replace the WHOLE site with exactly these files. Files that are not included are removed.

        Use it to publish a site from scratch. To change only some pages use ``set_site_files``, which keeps the rest.
        A site needs an ``/index.html``. Content is text, or ``{"base64": "..."}`` for binary files.
        """
        return _call(lambda c: c.publish(site_id, files))

    # ------------------------------------------------------------------
    # Domains
    # ------------------------------------------------------------------

    @mcp.tool()
    def list_site_domains(site_id: str) -> str:
        """List the addresses of a hosted site: the default address and any connected or pending custom domains.

        A domain that is not active yet comes with ``setup_instructions``: the DNS records to add and how.
        """
        return _call(lambda c: {"domains": [_with_instructions(d) for d in c.list_domains(site_id).get("domains", [])]})

    @mcp.tool()
    def add_site_domain(site_id: str, hostname: str) -> str:
        """Connect a custom domain such as ``www.acme.com`` to a hosted site.

        Returns the domain with ``setup_instructions``: the DNS records the user must add at their DNS provider.
        Walk the user through them (or add them yourself if you have access and they agree), then call
        ``check_site_domain`` until the status is ``active``. A domain that is already connected to another page is
        refused. The first domain that becomes active is served as the main address.
        """
        return _call(lambda c: {"domain": _with_instructions(c.add_domain(site_id, hostname).get("domain", {}))})

    @mcp.tool()
    def check_site_domain(site_id: str, domain_id: str) -> str:
        """Re-check a custom domain's DNS and certificate. ``status`` goes pending → validating → active (or failed).

        While it is not active, ``setup_instructions`` repeats what is still to do.
        """
        return _call(lambda c: {"domain": _with_instructions(c.check_domain(site_id, domain_id).get("domain", {}))})

    @mcp.tool()
    def set_main_site_domain(site_id: str, domain_id: str) -> str:
        """Make a connected domain the main address of the site; the site's other addresses then redirect to it."""
        return _call(lambda c: c.set_main_domain(site_id, domain_id) or {"ok": True})

    @mcp.tool()
    def remove_site_domain(site_id: str, domain_id: str) -> str:
        """Disconnect a custom domain from a site. Ask the user first: the address stops working. The default address can't be removed."""
        return _call(lambda c: c.remove_domain(site_id, domain_id) or {"ok": True})
