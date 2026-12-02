import asyncio
import json

from mcp.server.fastmcp import FastMCP

from plurity_mcp.config import get_config
from plurity_mcp.tools.auth import register_auth_tools
from plurity_mcp.tools.hosting import dns_instructions, register_site_tools
from plurity_mcp.tools.toll import register_toll_tools

DOMAIN = {
    "hostname": "www.acme.com", "status": "pending",
    "dns_records": [
        {"type": "CNAME", "name": "www.acme.com", "value": "domains.plurity.ai", "purpose": "Send traffic"},
        {"type": "TXT", "name": "_cf-custom-hostname.www.acme.com", "value": "tok", "purpose": "Prove ownership"},
    ],
}


def build():
    mcp = FastMCP("test")
    register_auth_tools(mcp)
    register_toll_tools(mcp, get_config())
    register_site_tools(mcp, get_config())
    return mcp


def test_the_server_offers_login_sites_pages_and_domains_but_no_audit_or_intelligence():
    names = {t.name for t in asyncio.run(build().list_tools())}
    assert {"login", "whoami", "logout", "list_site_files", "get_site_file", "set_site_files", "publish_site",
            "list_site_domains", "add_site_domain", "check_site_domain", "set_main_site_domain", "remove_site_domain",
            "list_toll_sites", "create_toll_qa_pair"} <= names
    assert not [n for n in names if "audit" in n or "intelligence" in n or "scan" in n or "source" in n]


def test_tools_ask_for_a_login_instead_of_failing_obscurely():
    mcp = build()
    for tool, args in (("list_site_files", {"site_id": "s"}), ("add_site_domain", {"site_id": "s", "hostname": "www.acme.com"}), ("list_toll_sites", {})):
        result = asyncio.run(mcp.call_tool(tool, args))
        text = result[0][0].text if isinstance(result, tuple) else result[0].text
        assert "login" in json.loads(text)["error"], tool


def test_instructions_list_every_record_and_say_what_to_do_next():
    text = dns_instructions(DOMAIN)
    assert "CNAME  name: www.acme.com  value: domains.plurity.ai" in text
    assert "TXT  name: _cf-custom-hostname.www.acme.com  value: tok" in text
    assert "check_site_domain" in text
    assert "go-ahead" in text
    assert "apex" not in text


def test_instructions_warn_about_a_root_domain_and_vanish_once_active():
    assert "apex" in dns_instructions({**DOMAIN, "hostname": "acme.com"})
    assert dns_instructions({**DOMAIN, "status": "active"}) is None
