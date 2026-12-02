#!/usr/bin/env bash
# Builds plugin-dev/: the plugin with its MCP server run from THIS checkout against the local Plurity stack
# (accounts :3003, toll :3002), with its own stored login. Nothing here is committed.
#
#   scripts/dev-plugin.sh && claude --plugin-dir plugin-dev
#
# Override the targets with ACCOUNTS_URL / TOLL_URL / CONFIG_DIR.
set -euo pipefail

root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
out="$root/plugin-dev"

rm -rf "$out"
cp -R "$root/plugin" "$out"

ROOT="$root" ACCOUNTS_URL="${ACCOUNTS_URL:-http://localhost:3003}" TOLL_URL="${TOLL_URL:-http://localhost:3002}" \
CONFIG_DIR="${CONFIG_DIR:-$HOME/.config/plurity-dev}" OUT="$out" python3 - <<'PY'
import json, os
config = {"mcpServers": {"plurity": {
    "command": "uv",
    "args": ["run", "--directory", os.environ["ROOT"], "plurity-mcp"],
    "env": {
        "PLURITY_ACCOUNTS_URL": os.environ["ACCOUNTS_URL"],
        "PLURITY_TOLL_URL": os.environ["TOLL_URL"],
        "PLURITY_CONFIG_DIR": os.environ["CONFIG_DIR"],
    },
}}}
json.dump(config, open(os.path.join(os.environ["OUT"], ".mcp.json"), "w"), indent=2)
PY

echo "Built $out"
echo "  MCP server: uv run --directory $root plurity-mcp"
echo "  accounts:   ${ACCOUNTS_URL:-http://localhost:3003}   toll: ${TOLL_URL:-http://localhost:3002}"
echo "Start Claude with:  claude --plugin-dir $out"
