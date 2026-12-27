"""Offline-Tests für Login, Token und sichere Pfade.
Aufruf: python -m pytest scripts/tests/test_auth_security.py"""
import asyncio
import hashlib
import json
import sys
import time
from pathlib import Path

import pytest
from starlette.requests import Request
from starlette.responses import Response

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend.auth import auth_config, auth_middleware as mw, auth_tokens  # noqa: E402
from backend.infra.safe_paths import resolve_inside, safe_filename  # noqa: E402

SECRET = "x" * 40
GOOD = {"jwt_secret": SECRET, "dashboard": {"password_hash": "$2b$12$test"}}


def request(path="/api/modules", token=None):
    headers = [(b"cookie", f"pallas_token={token}".encode())] if token else []
    return Request({"type": "http", "method": "GET", "path": path,
                    "headers": headers, "query_string": b"",
                    "server": ("test", 443), "scheme": "https"})


def status(path="/api/modules", token=None):
    result = asyncio.run(mw.require_auth(request(path, token)))
    return None if result is None else result.status_code


@pytest.fixture
def config(tmp_path, monkeypatch):
    file = tmp_path / "auth.json"
    file.write_text(json.dumps(GOOD))
    monkeypatch.setenv("AUTH_CONFIG_PATH", str(file))
    monkeypatch.delenv("PALLAS_DEV_NO_AUTH", raising=False)
    monkeypatch.setattr(
        mw, "revoked_tokens", auth_tokens.RevokedTokens(tmp_path / "revoked.json"))
    return file


def test_valid_token_passes_and_missing_is_rejected(config):
    assert status(token=auth_tokens.create_token(SECRET)) is None
    assert status() == 401


@pytest.mark.parametrize("content", [
    None, "", "[]", "{}", json.dumps({**GOOD, "jwt_secret": "kurz"}),
    json.dumps({**GOOD, "dashboard": {"password_hash": "klartext"}}),
])
def test_broken_config_rejects_and_stops_startup(config, content):
    config.unlink() if content is None else config.write_text(content)
    assert status(token=auth_tokens.create_token(SECRET)) == 503
    with pytest.raises(auth_config.AuthConfigError):
        mw.verify_auth_setup()


def test_dev_mode_never_works_when_config_path_is_set(config, monkeypatch):
    config.unlink()
    monkeypatch.setenv("PALLAS_DEV_NO_AUTH", "1")
    assert not auth_config.is_dev_mode()
    monkeypatch.delenv("AUTH_CONFIG_PATH")
    monkeypatch.setattr(auth_config, "DEFAULT_CONFIG_PATH", str(config))
    assert auth_config.is_dev_mode() and status() is None
    monkeypatch.delenv("PALLAS_DEV_NO_AUTH")
    assert status() == 503


def test_forged_old_and_expired_tokens(config, monkeypatch):
    token = auth_tokens.create_token(SECRET)
    expires = str(int(time.time()) + 999)
    old = expires + "." + hashlib.sha256(f"{expires}.{SECRET}".encode()).hexdigest()
    bad = [token[:-1] + ("0" if token[-1] != "0" else "1"), old, "a.b.c.d", "...",
           "x", auth_tokens.create_token("y" * 40)]
    assert [status(token=t) for t in bad] == [401] * len(bad)
    now = time.time()
    monkeypatch.setattr(auth_tokens.time, "time", lambda: now + 8 * 86400)
    assert status(token=token) == 401


def test_logout_revokes_only_this_token_and_survives_restart(config, monkeypatch):
    one, two = (auth_tokens.create_token(SECRET) for _ in range(2))
    response = Response()
    asyncio.run(mw.logout(request("/api/auth/logout", one), response))
    assert "secure" in response.headers["set-cookie"].lower()
    monkeypatch.setattr(mw, "revoked_tokens",
                        auth_tokens.RevokedTokens(config.parent / "revoked.json"))
    assert status(token=one) == 401
    assert status(token=two) is None


def test_paths_stay_inside(tmp_path):
    base = tmp_path / "frontend"
    base.mkdir()
    (base / "favicon.ico").write_text("ok")
    secret = tmp_path / "secret"
    secret.write_text("nein")
    (base / "link").symlink_to(secret)
    assert resolve_inside(base, "favicon.ico") == (base / "favicon.ico").resolve()
    for bad in ["../secret", str(secret), "link", "", "a\x00b", "fehlt"]:
        assert resolve_inside(base, bad) is None


def test_upload_names():
    assert safe_filename("Skript 1.pdf") == "Skript 1.pdf"
    assert safe_filename("../../data/x.pdf") == "x.pdf"
    assert safe_filename("C:\\tmp\\x.pdf") == "x.pdf"
    assert [safe_filename(n) for n in [None, "", "..", "a/", "a\x00.pdf"]] == [None] * 5
