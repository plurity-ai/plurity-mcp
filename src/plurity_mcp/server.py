"""Plurity MCP server.

Starts without any credentials, so the ``login`` tool is always available. The other tools resolve the key on every
call and tell the agent to log in when there is none.
"""

from __future__ import annotations

import sys

from mcp.server.fastmcp import FastMCP

INSTRUCTIONS = """\
Plurity hosts websites and landing pages for the user and tracks how AI agents and people use them.

First use: if a tool answers "Not logged in", call `login`, show the user the link and code it returns, wait for them to \
approve in the browser, then call `login` again.

Typical jobs:
- New site: `create_toll_site`, then `publish_site` with at least an /index.html. Every site also answers on a default \
address at plurity.ai. `list_site_domains` shows it.
- Add or change a page (for example a campaign landing page): `list_site_files` for the current version, then \
`set_site_files` with the new file and that version as base_version. Other files are kept. A file /spring.html is served \
at /spring. Remove pages with the `delete` argument.
- Own domain: `add_site_domain`, give the user the DNS records from `setup_instructions` (or add them yourself if you have \
access to their DNS and they agree), then `check_site_domain` until it is `active`. Only connect a domain the user owns.
- Questions and answers that Plurity publishes as pages and in llms.txt: the toll Q&A tools.

Be careful with: `publish_site` (replaces everything), `remove_site_domain` (the address stops working) and anything that \
deletes. Ask the user first.
"""

mcp = FastMCP("Plurity", instructions=INSTRUCTIONS)


def main() -> None:
    """Register all tools and start serving over stdio."""
    from .config import get_config
    from .tools.auth import register_auth_tools
    from .tools.hosting import register_site_tools
    from .tools.toll import register_toll_tools

    config = get_config()
    register_auth_tools(mcp)
    register_toll_tools(mcp, config)
    register_site_tools(mcp, config)
    print("[plurity-mcp] Starting", file=sys.stderr, flush=True)
    mcp.run()
