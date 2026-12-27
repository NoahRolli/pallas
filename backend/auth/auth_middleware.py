# Auth-Middleware für Pallas auf dem Olymp-Server
# Passwort-Hash (bcrypt) und Secret aus /etc/olymp/auth.json,
# gleiche Datei wie das Olymp Dashboard
# Cookie-Name: pallas_token (kein Konflikt mit olymp_token)

import time
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from backend.auth.auth_config import (
    AuthConfigError, check_auth_at_startup, is_dev_mode, load_auth_config,
)
from backend.auth.auth_tokens import (
    TOKEN_MAX_AGE, RevokedTokens, create_token, read_token,
)
from backend.infra.config import DB_PATH

COOKIE_NAME = "pallas_token"
COOKIE_FLAGS = {"httponly": True, "samesite": "strict", "secure": True}
EXEMPT_PATHS = {"/api/auth/login", "/api/auth/check"}

# Gesperrte Token liegen neben der DB, also auf dem Tresor
revoked_tokens = RevokedTokens(Path(DB_PATH).parent / "auth_revoked.json")

# Rate-Limiting: Fehlversuche tracken (im RAM)
_failed_attempts: dict[str, list[float]] = {}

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


def _check_rate_limit(client_ip: str, config: dict) -> None:
    """Rate-Limiting prüfen — zu viele Fehlversuche = Sperre"""
    max_attempts = config.get("rate_limit", {}).get("max_attempts", 5)
    lockout_min = config.get("rate_limit", {}).get("lockout_minutes", 15)
    cutoff = time.time() - (lockout_min * 60)

    recent = [t for t in _failed_attempts.get(client_ip, []) if t > cutoff]
    if recent:
        _failed_attempts[client_ip] = recent
    else:
        _failed_attempts.pop(client_ip, None)
    if len(recent) >= max_attempts:
        raise HTTPException(
            status_code=429,
            detail=f"Zu viele Fehlversuche. Warte {lockout_min} Minuten."
        )


@router.post("/api/auth/login")
async def login(req: LoginRequest, request: Request, response: Response):
    """Login-Endpunkt — prüft Passwort gegen auth.json"""
    import bcrypt

    config = _config_or_503()
    client_ip = request.client.host if request.client else "unknown"
    _check_rate_limit(client_ip, config)

    stored_hash = config["dashboard"]["password_hash"]
    if not bcrypt.checkpw(req.password.encode(), stored_hash.encode()):
        _failed_attempts.setdefault(client_ip, []).append(time.time())
        raise HTTPException(status_code=401, detail="Falsches Passwort")

    response.set_cookie(
        key=COOKIE_NAME,
        value=create_token(config["jwt_secret"]),
        max_age=TOKEN_MAX_AGE,
        **COOKIE_FLAGS,
    )
    return {"status": "ok"}


@router.post("/api/auth/logout")
async def logout(request: Request, response: Response):
    """Logout — Token serverseitig sperren und Cookie löschen"""
    if not is_dev_mode():
        session = _valid_session(request, _config_or_503())
        if session is not None:
            revoked_tokens.revoke(*session)
    response.delete_cookie(key=COOKIE_NAME, **COOKIE_FLAGS)
    return {"status": "ok"}


@router.get("/api/auth/check")
async def check_auth(request: Request):
    """Auth-Status prüfen — gibt 200 wenn eingeloggt"""
    if is_dev_mode():
        raise HTTPException(status_code=404, detail="Login ist nicht aktiv")
    if _valid_session(request, _config_or_503()) is None:
        raise HTTPException(status_code=401, detail="Nicht eingeloggt")
    return {"status": "ok"}


async def require_auth(request: Request):
    """Middleware-kompatible Auth-Prüfung
    Gibt None zurück wenn OK, sonst eine JSONResponse (401 oder 503)"""
    path = request.url.path
    if not path.startswith("/api/") or path in EXEMPT_PATHS:
        return None
    if is_dev_mode():
        return None
    try:
        config = _config_or_503()
    except HTTPException as error:
        return JSONResponse(
            status_code=error.status_code, content={"detail": error.detail}
        )
    if _valid_session(request, config) is None:
        return JSONResponse(
            status_code=401, content={"detail": "Nicht eingeloggt"}
        )
    return None
