import httpx
import pytest

from plurity_mcp.auth import LoginError, PendingLogin, poll_login, start_login


def response(status, body=None):
    return httpx.Response(status, json=body if body is not None else {})


class Script:
    """A fake `post` that answers from a list and records the calls."""

    def __init__(self, *answers):
        self.answers = list(answers)
        self.calls = []

    def __call__(self, url, **kwargs):
        self.calls.append((url, kwargs.get("json")))
        return self.answers.pop(0)


class Clock:
    def __init__(self):
        self.t = 0.0
        self.slept = []

    def now(self):
        return self.t

    def sleep(self, s):
        self.slept.append(s)
        self.t += s


PENDING = PendingLogin("dev-code", "ABCD-EFGH", "https://a/device", "https://a/device?user_code=ABCD-EFGH", 5.0, 600.0)
APPROVED = {"access_token": "plt_key", "org_id": "o1", "org_name": "Acme", "org_slug": "acme"}


def poll(post, wait_s=60.0, clock=None):
    clock = clock or Clock()
    return poll_login(PENDING, "https://a", wait_s, post=post, sleep=clock.sleep, now=clock.now)


def test_start_login_returns_what_the_user_needs():
    post = Script(response(200, {"device_code": "d", "user_code": "ABCD-EFGH", "verification_uri": "u", "verification_uri_complete": "uc", "expires_in": 600, "interval": 5}))
    pending = start_login("https://a", "My machine", post=post, now=lambda: 100.0)
    assert (pending.user_code, pending.verification_uri_complete, pending.interval, pending.expires_at) == ("ABCD-EFGH", "uc", 5.0, 700.0)
    assert post.calls == [("https://a/api/v1/device/code", {"client_name": "My machine"})]


def test_start_login_explains_a_rate_limit_and_server_errors():
    with pytest.raises(LoginError, match="Too many"):
        start_login("https://a", post=Script(response(429)))
    with pytest.raises(LoginError, match="HTTP 500"):
        start_login("https://a", post=Script(response(500)))


def test_polls_until_the_user_approves():
    clock = Clock()
    creds = poll(Script(response(400, {"error": "authorization_pending"}), response(400, {"error": "authorization_pending"}), response(200, APPROVED)), clock=clock)
    assert (creds.api_key, creds.org_name) == ("plt_key", "Acme")
    assert clock.slept == [5.0, 5.0]


def test_sends_the_device_code_each_time():
    post = Script(response(200, APPROVED))
    poll(post)
    assert post.calls == [("https://a/api/v1/device/token", {"device_code": "dev-code"})]


def test_slows_down_when_told_to():
    clock = Clock()
    poll(Script(response(400, {"error": "slow_down", "interval": 10}), response(200, APPROVED)), clock=clock)
    assert clock.slept == [10.0]


def test_gives_control_back_when_the_wait_is_over_without_giving_up():
    clock = Clock()
    assert poll(Script(*[response(400, {"error": "authorization_pending"})] * 10), wait_s=12.0, clock=clock) is None
    assert sum(clock.slept) <= 12.0


def test_a_denied_or_expired_request_raises():
    with pytest.raises(LoginError, match="denied"):
        poll(Script(response(400, {"error": "access_denied"})))
    with pytest.raises(LoginError, match="expired"):
        poll(Script(response(400, {"error": "expired_token"})))
    clock = Clock()
    clock.t = 601.0
    with pytest.raises(LoginError, match="expired"):
        poll(Script(), clock=clock)


def test_an_unknown_error_stops_instead_of_looping():
    with pytest.raises(LoginError, match="invalid_grant"):
        poll(Script(response(400, {"error": "invalid_grant"})))
