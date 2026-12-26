import runpy

import pytest


@pytest.mark.parametrize("key", [None, ""])
def test_missing_key_stops_startup(monkeypatch, key):
    monkeypatch.setattr("dotenv.load_dotenv", lambda: None)
    if key is None:
        monkeypatch.delenv("ENCRYPTION_KEY", raising=False)
    else:
        monkeypatch.setenv("ENCRYPTION_KEY", key)

    with pytest.raises(RuntimeError, match="ENCRYPTION_KEY"):
        runpy.run_module("src.config")
