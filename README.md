# plurity-mcp

[MCP](https://modelcontextprotocol.io) server for [Plurity](https://plurity.ai): host sites and landing pages, add and change pages, connect your own domain, and manage the Q&A that Plurity publishes for AI agents.

## Installation

```bash
uvx plurity-mcp
```

Add it to your MCP client, for example Claude Desktop (`~/Library/Application Support/Claude/claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "plurity": {
      "command": "uvx",
      "args": ["plurity-mcp"]
    }
  }
}
```

## Claude Code plugin

The plugin adds skills on top of the tools: `/plurity:login`, `/plurity:publish-site`, `/plurity:add-page` and `/plurity:connect-domain`. It starts the MCP server for you.

```
/plugin marketplace add plurity-ai/plurity-mcp
/plugin install plurity@plurity
```

## Logging in

No key to copy. Ask your assistant to log in to Plurity (the `login` tool):

1. It shows a link and a code.
2. Open the link, sign in, choose the organization and click **Approve**. Only approve a request you started yourself.
3. Ask the assistant to continue. The key is stored in `~/.config/plurity/credentials.json` (readable only by you).

The key belongs to the organization you picked and can be revoked any time on the API keys page at [account.plurity.ai](https://account.plurity.ai). `logout` forgets it on this machine.

You can also log in from a terminal with `plurity-mcp-setup`, or skip the login by setting `PLURITY_API_KEY` to a `plt_` key (it takes precedence over the stored login).

## Tools

### Account

| Tool | Description |
|---|---|
| `login` | Browser login (returns a link and code, call again after approving) |
| `whoami` | Which organization the stored key belongs to, and whether it is still valid |
| `logout` | Forget the stored login on this machine |

### Hosted sites: pages, files, publishing

| Tool | Description |
|---|---|
| `list_site_files` | Files of the live version, with its `version` |
| `get_site_file` | Read one file |
| `set_site_files` | Add, replace or delete pages and other files; everything else is kept. Pass `base_version` so a concurrent publish is never undone |
| `publish_site` | Replace the whole site with exactly these files |

### Domains

| Tool | Description |
|---|---|
| `list_site_domains` | The default address and custom domains, with setup steps for any that are not connected yet |
| `add_site_domain` | Connect a domain; returns the DNS records to add and how |
| `check_site_domain` | Re-check DNS and certificate until the domain is `active` |
| `set_main_site_domain` | Serve the site under this domain; the others redirect to it |
| `remove_site_domain` | Disconnect a domain |

### Sites and Q&A (agent traffic and llms.txt)

| Tool | Description |
|---|---|
| `list_toll_sites` / `create_toll_site` / `get_toll_site` / `update_toll_site` | Your sites |
| `get_toll_installation_instructions` | Integration snippets for HTML/Next.js/React/GTM |
| `list_toll_qa_pairs` / `create_toll_qa_pair` / `update_toll_qa_pair` / `delete_toll_qa_pair` | Q&A entries that become pages and llms.txt |
| `get_toll_traffic` / `list_toll_events` | Agent traffic (visitor-identifying fields are redacted) |
| `get_toll_llms_txt` | The currently served llms.txt |

## Configuration

| Variable | Default | Description |
|---|---|---|
| `PLURITY_API_KEY` | | A `plt_` key; replaces the browser login |
| `PLURITY_ACCOUNTS_URL` | `https://account.plurity.ai` | Accounts API (login) |
| `PLURITY_TOLL_URL` | `https://toll.plurity.ai` | Sites API |
| `PLURITY_CONFIG_DIR` | `~/.config/plurity` | Where the login is stored |

An older `~/.config/plurity/config.toml` with `[mcp] api_key = "plt_..."` still works.

## Upgrading from 0.1

The Audit and Intelligence tools are gone (those services were retired), and the `PLURITY_AUDIT_*`, `PLURITY_INTELLIGENCE_*` and `*_ENABLED` settings no longer exist. The server no longer checks the key at startup and exits; it starts without a key and asks for a login when a tool needs one.

## Development

```bash
git clone https://github.com/plurity-oss/plurity-mcp
cd plurity-mcp
uv sync
uv run pytest
uv run plurity-mcp-setup   # log in
uv run plurity-mcp         # run locally
```

### Trying the plugin against a local Plurity stack

```bash
scripts/dev-plugin.sh              # writes plugin-dev/ (gitignored): this checkout's server, localhost URLs, its own login
claude --plugin-dir plugin-dev     # then /reload-plugins after edits
```

Override the targets with `ACCOUNTS_URL`, `TOLL_URL` and `CONFIG_DIR`.

## License

MIT
