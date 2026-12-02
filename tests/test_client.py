import json

import httpx

from plurity_mcp.client import TollClient


def client_with(handler) -> TollClient:
    c = TollClient(api_key="plt_test", base_url="https://toll.example")
    c._client = httpx.Client(base_url="https://toll.example", transport=httpx.MockTransport(handler), headers={"Authorization": "Bearer plt_test"})
    return c


def test_reading_a_file_sends_its_path_as_a_query_parameter():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        return httpx.Response(200, json={"path": "/a.html", "content": "x"})

    assert client_with(handler).get_file("s1", "/a.html")["content"] == "x"
    assert seen["url"] == "https://toll.example/api/v1/sites/s1/files?path=%2Fa.html"


def test_patching_files_sends_only_what_was_given():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["method"], seen["body"] = request.method, json.loads(request.content)
        return httpx.Response(200, json={"version": "v2"})

    client_with(handler).patch_files("s1", set={"/a.html": "x"}, delete=["/b.html"], base_version="v1")
    assert seen["method"] == "PATCH"
    assert seen["body"] == {"source": "mcp", "set": {"/a.html": "x"}, "delete": ["/b.html"], "baseVersion": "v1"}
    client_with(handler).patch_files("s1", delete=["/b.html"])
    assert seen["body"] == {"source": "mcp", "delete": ["/b.html"]}


def test_calls_that_answer_with_no_content_return_an_empty_result():
    handler = lambda request: httpx.Response(204)  # noqa: E731
    c = client_with(handler)
    assert c.remove_domain("s1", "d1") == {}
    assert c.set_main_domain("s1", "d1") == {}
