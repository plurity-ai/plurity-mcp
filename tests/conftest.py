import pytest


@pytest.fixture(autouse=True)
def isolated_config(tmp_path, monkeypatch):
    """Never read or write the developer's real ~/.config/plurity."""
    monkeypatch.setenv("PLURITY_CONFIG_DIR", str(tmp_path))
    for var in ("PLURITY_API_KEY", "PLURITY_ACCOUNTS_URL", "PLURITY_TOLL_URL"):
        monkeypatch.delenv(var, raising=False)
    return tmp_path
