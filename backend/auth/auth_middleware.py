# Auth-Middleware für Pallas auf dem Olymp-Server
# Passwort-Hash (bcrypt) und Secret aus /etc/olymp/auth.json,
# gleiche Datei wie das Olymp Dashboard
# Cookie-Name: pallas_token (kein Konflikt mit olymp_token)

from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from backend.auth.auth_config import (
    AuthConfigError, check_auth_at_startup, is_dev_mode, load_auth_config,
)
from backend.auth.kleis_grant import HEADER, valid_grant
from backend.auth.rate_limit import RateLimiter
from backend.auth.session_context import DEV_SESSION, set_session_id
from backend.auth.auth_tokens import (
    TOKEN_MAX_AGE, RevokedTokens, create_token, read_token,
)
from backend.infra.config import DB_PATH
from backend.journal.services.session_service import session_manager

COOKIE_NAME = "pallas_token"
COOKIE_FLAGS = {"httponly": True, "samesite": "strict", "secure": True}
EXEMPT_PATHS = {"/api/auth/login", "/api/auth/check"}

# Gesperrte Token liegen neben der DB, also auf dem Tresor
revoked_tokens = RevokedTokens(Path(DB_PATH).parent / "auth_revoked.json")

login_limiter = RateLimiter()
KLEIS_KEY_FILE = Path("/run/secrets/kleis-grant.key")

# Router für Login/Logout Endpunkte
router = APIRouter(tags=["auth"])


class LoginRequest(BaseModel):
    """Schema für Login-Anfrage"""
    password: str


def verify_auth_setup() -> None:
    """Beim Start aufrufen — ohne gültige Config startet Pallas nicht"""
    check_auth_at_startup()
    revoked_tokens.load()


def _config_or_503() -> dict:
    """Config laden — bei Problemen ablehnen statt durchlassen"""
    try:
        return load_auth_config()
    except AuthConfigError as error:
        print(f"[auth] {error}")
        raise HTTPException(
            status_code=503, detail="Login nicht verfügbar"
        ) from None


def _valid_session(request: Request, config: dict) -> tuple[str, int] | None:
    """Gültiges, nicht gesperrtes Token aus dem Cookie lesen"""
    session = read_token(
        request.cookies.get(COOKIE_NAME), config["jwt_secret"]
    )
    if session is None or revoked_tokens.is_revoked(session[0]):
        return None
    return session


def _set_login_cookie(response: Response, config: dict) -> None:
    response.set_cookie(
        key=COOKIE_NAME,
        value=create_token(config["jwt_secret"]),
        max_age=TOKEN_MAX_AGE,
        **COOKIE_FLAGS,
    )


@router.post("/api/auth/login")
async def login(req: LoginRequest, request: Request, response: Response):
    """Login-Endpunkt — prüft Passwort gegen auth.json"""
    import bcrypt

    config = _config_or_503()
    client_ip = request.client.host if request.client else "unknown"
    limits = config.get("rate_limit", {})
    login_limiter.check(
        client_ip, limits.get("max_attempts", 5), limits.get("lockout_minutes", 15)
    )

    stored_hash = config["dashboard"]["password_hash"]
    if not bcrypt.checkpw(req.password.encode(), stored_hash.encode()):
        login_limiter.record_failure(client_ip)
        raise HTTPException(status_code=401, detail="Falsches Passwort")

    _set_login_cookie(response, config)
    return {"status": "ok"}


@router.post("/api/auth/logout")
async def logout(request: Request, response: Response):
    """Logout — Journal und Token sperren, Cookie löschen"""
    session_manager.lock()
    if not is_dev_mode():
        session = _valid_session(request, _config_or_503())
        if session is not None:
            revoked_tokens.revoke(*session)
    response.delete_cookie(key=COOKIE_NAME, **COOKIE_FLAGS)
    return {"status": "ok"}


@router.get("/api/auth/check")
async def check_auth(request: Request, response: Response):
    """Auth-Status prüfen — gibt 200 wenn eingeloggt.
    Das Wandpanel wird hier mit einem Nachweis von Kleis angemeldet"""
    if is_dev_mode():
        raise HTTPException(status_code=404, detail="Login ist nicht aktiv")
    config = _config_or_503()
    if _valid_session(request, config) is None:
        if not valid_grant(request.headers.get(HEADER), "pallas", KLEIS_KEY_FILE):
            raise HTTPException(status_code=401, detail="Nicht eingeloggt")
        _set_login_cookie(response, config)
    return {"status": "ok"}


async def require_auth(request: Request):
    """Middleware-kompatible Auth-Prüfung
    Gibt None zurück wenn OK, sonst eine JSONResponse (401 oder 503)"""
    set_session_id(None)
    path = request.url.path
    if not path.startswith("/api/") or path in EXEMPT_PATHS:
        return None
    if is_dev_mode():
        set_session_id(DEV_SESSION)
        return None
    try:
        config = _config_or_503()
    except HTTPException as error:
        return JSONResponse(
            status_code=error.status_code, content={"detail": error.detail}
        )
    session = _valid_session(request, config)
    if session is None:
        return JSONResponse(
            status_code=401, content={"detail": "Nicht eingeloggt"}
        )
    # Ab hier weiss der restliche Code, welches Gerät anfragt
    set_session_id(session[0])
    return None
