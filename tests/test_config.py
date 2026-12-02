import json
import stat

import pytest

from plurity_mcp.config import (
    Credentials, NotLoggedInError, accounts_url, clear_credentials, get_config, load_credentials, save_credentials, toll_url,
)


def test_nothing_stored_means_not_logged_in():
    assert load_credentials() is None
    with pytest.raises(NotLoggedInError, match="login"):
        get_config().api_key


def test_saved_credentials_round_trip_and_are_private(isolated_config):
    path = save_credentials(Credentials(api_key="plt_abc", org_id="o1", org_name="Acme", org_slug="acme"))
    assert load_credentials() == Credentials(api_key="plt_abc", org_id="o1", org_name="Acme", org_slug="acme")
    assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_saving_again_keeps_the_file_private(isolated_config):
    save_credentials(Credentials(api_key="plt_one"))
    path = save_credentials(Credentials(api_key="plt_two"))
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    assert load_credentials().api_key == "plt_two"


def test_environment_key_wins_over_the_stored_login(monkeypatch):
    save_credentials(Credentials(api_key="plt_stored"))
    monkeypatch.setenv("PLURITY_API_KEY", "plt_env")
    assert get_config().api_key == "plt_env"


def test_a_login_takes_effect_without_a_restart():
    config = get_config()
    with pytest.raises(NotLoggedInError):
        config.api_key
    save_credentials(Credentials(api_key="plt_new"))
    assert config.api_key == "plt_new"


def test_logout_forgets_only_the_stored_login(monkeypatch):
    assert clear_credentials() is False
    save_credentials(Credentials(api_key="plt_abc"))
    assert clear_credentials() is True
    assert load_credentials() is None


def test_a_damaged_credentials_file_counts_as_logged_out(isolated_config):
    (isolated_config / "credentials.json").write_text("{not json")
    assert load_credentials() is None
    (isolated_config / "credentials.json").write_text(json.dumps({"api_key": ""}))
    assert load_credentials() is None


def test_older_config_toml_is_still_read(isolated_config):
    (isolated_config / "config.toml").write_text('[mcp]\napi_key = "plt_legacy"\ntoll_base_url = "http://localhost:3002/"\n')
    assert load_credentials().api_key == "plt_legacy"
    assert toll_url() == "http://localhost:3002"


def test_urls_default_and_can_be_overridden(monkeypatch):
    assert accounts_url() == "https://account.plurity.ai"
    assert toll_url() == "https://toll.plurity.ai"
    monkeypatch.setenv("PLURITY_ACCOUNTS_URL", "http://localhost:3003/")
    assert accounts_url() == "http://localhost:3003"
