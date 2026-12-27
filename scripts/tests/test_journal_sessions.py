"""Offline-Tests: Journal-Freigabe gilt pro Gerät.
Aufruf: python -m pytest scripts/tests/test_journal_sessions.py"""
import json
import sys
from pathlib import Path

import pytest
from starlette.applications import Starlette
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import PlainTextResponse
from starlette.routing import Route
from starlette.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from backend.auth import auth_middleware as mw, auth_tokens  # noqa: E402
from backend.auth.rate_limit import RateLimiter  # noqa: E402
from backend.auth.session_context import set_session_id  # noqa: E402
from backend.journal.services import session_service as sessions  # noqa: E402

SECRET = "x" * 40
KEY = b"k" * 32
manager = sessions.session_manager


@pytest.fixture(autouse=True)
def clean():
    manager._grants, manager._aes_key = {}, None
    yield
    set_session_id(None)


def as_device(name):
    set_session_id(name)
    return manager


def test_unlock_counts_only_for_this_device():
    as_device("mac").unlock(KEY)
    assert as_device("mac").get_key() == KEY
    assert not as_device("panel").is_active()
    assert not as_device(None).is_active()
    with pytest.raises(RuntimeError):
        as_device("panel").get_key()


def test_unlock_without_login_is_refused():
    with pytest.raises(RuntimeError):
        as_device(None).unlock(KEY)


def test_lock_keeps_other_devices_and_last_one_drops_key():
    as_device("mac").unlock(KEY)
    as_device("iphone").unlock(KEY)
    as_device("panel").lock()
    as_device("mac").lock()
    assert not as_device("mac").is_active()
    assert as_device("iphone").is_active()
    as_device("iphone").lock()
    assert manager._aes_key is None


def test_expires_after_maximum(monkeypatch):
    now = sessions.time.time()
    as_device("mac").unlock(KEY)
    monkeypatch.setattr(sessions.time, "time", lambda: now + 11.9 * 3600)
    assert manager.is_active()
    monkeypatch.setattr(sessions.time, "time", lambda: now + 12.1 * 3600)
    assert not manager.is_active()
    assert manager._aes_key is None


def test_through_middleware(tmp_path, monkeypatch):
    """Ganzer Weg: Cookie → Middleware → normale Route im Threadpool"""
    config = tmp_path / "auth.json"
    config.write_text(json.dumps(
        {"jwt_secret": SECRET, "dashboard": {"password_hash": "$2b$x"}}))
    monkeypatch.setenv("AUTH_CONFIG_PATH", str(config))
    monkeypatch.setattr(
        mw, "revoked_tokens", auth_tokens.RevokedTokens(tmp_path / "revoked.json"))

    def unlock(request):
        manager.unlock(KEY)
        return PlainTextResponse("ok")

    def read(request):
        return PlainTextResponse("offen" if manager.is_active() else "zu")

    async def guard(request, call_next):
        return await mw.require_auth(request) or await call_next(request)

    app = Starlette(routes=[Route("/api/unlock", unlock), Route("/api/read", read)])
    app.add_middleware(BaseHTTPMiddleware, dispatch=guard)
    mac, panel = (
        TestClient(app, cookies={"pallas_token": auth_tokens.create_token(SECRET)})
        for _ in range(2)
    )
    assert mac.get("/api/unlock").text == "ok"
    assert mac.get("/api/read").text == "offen"
    assert panel.get("/api/read").text == "zu"
    assert TestClient(app).get("/api/read").status_code == 401


def test_rate_limit():
    limiter = RateLimiter()
    for _ in range(5):
        limiter.check("journal")
        limiter.record_failure("journal")
    with pytest.raises(Exception) as error:
        limiter.check("journal")
    assert error.value.status_code == 429
    limiter.reset("journal")
    limiter.check("journal")
