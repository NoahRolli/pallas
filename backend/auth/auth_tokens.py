# Login-Token erstellen, prüfen und sperren
# Format: v2.<Ablauf>.<ID>.<Signatur> — signiert mit HMAC-SHA256
# Gesperrte IDs (Logout) liegen neben der DB und überleben einen Neustart.
# Annahme: ein einziger Uvicorn-Prozess (so läuft Pallas im Container).

import hashlib
import hmac
import json
import os
import secrets
import time
from pathlib import Path

TOKEN_VERSION = "v2"
TOKEN_MAX_AGE = 60 * 60 * 24 * 7  # 7 Tage


def _sign(payload: str, secret: str) -> str:
    """HMAC-SHA256 — Präfix trennt Pallas von anderen Apps mit gleichem Secret"""
    message = f"pallas-login:{payload}".encode()
    return hmac.new(secret.encode(), message, hashlib.sha256).hexdigest()


def create_token(secret: str) -> str:
    """Neues Token mit zufälliger ID, damit es einzeln sperrbar ist"""
    expires = int(time.time()) + TOKEN_MAX_AGE
    payload = f"{TOKEN_VERSION}.{expires}.{secrets.token_hex(16)}"
    return f"{payload}.{_sign(payload, secret)}"


def read_token(token: str | None, secret: str) -> tuple[str, int] | None:
    """Signatur und Ablauf prüfen — gibt (ID, Ablauf) zurück oder None"""
    if not token:
        return None
    payload, _, signature = token.rpartition(".")
    # Zuerst die Signatur, erst danach den Inhalt auswerten
    if not hmac.compare_digest(
        signature.encode(), _sign(payload, secret).encode()
    ):
        return None
    version, expires, token_id = payload.split(".")
    if version != TOKEN_VERSION or time.time() > int(expires):
        return None
    return token_id, int(expires)


class RevokedTokens:
    """Liste gesperrter Token-IDs — enthält keine Geheimnisse"""

    def __init__(self, path: Path):
        self._path = path
        self._revoked: dict[str, int] | None = None

    def load(self) -> dict[str, int]:
        """Einmal laden. Kaputte Datei = Fehler, nicht leere Liste"""
        if self._revoked is None:
            if self._path.exists():
                data = json.loads(self._path.read_text(encoding="utf-8"))
                self._revoked = {str(k): int(v) for k, v in data.items()}
            else:
                self._revoked = {}
        return self._revoked

    def is_revoked(self, token_id: str) -> bool:
        return token_id in self.load()

    def revoke(self, token_id: str, expires: int) -> None:
        """Sperren, Abgelaufenes entfernen, atomar speichern"""
        revoked = self.load()
        now = time.time()
        for old_id in [k for k, exp in revoked.items() if exp < now]:
            del revoked[old_id]
        revoked[token_id] = expires
        tmp = self._path.with_suffix(".tmp")
        tmp.write_text(json.dumps(revoked), encoding="utf-8")
        os.replace(tmp, self._path)
