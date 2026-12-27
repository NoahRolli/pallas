"""Anmeldung des Wandpanels ohne Passwort.

Kleis (Sperrdienst auf Olymp) stellt nach einer Freigabe mit Face ID einen signierten
Nachweis aus, Caddy reicht ihn im Kopf X-Kleis-Grant weiter. Er gilt nur für diese App
und eine Minute. Fehlt die Schlüsseldatei, ist diese Anmeldung aus.
"""
import hashlib
import hmac
import time
from pathlib import Path

HEADER = "X-Kleis-Grant"
MAX_AHEAD = 120  # Sekunden, die ein Nachweis höchstens in der Zukunft enden darf


def valid_grant(value: str | None, app: str, key_file: Path) -> bool:
    if not value or not value.isascii() or len(value) > 200:
        return False
    body, _, signature = value.rpartition(".")
    try:
        key = bytes.fromhex(key_file.read_text().strip())
        if len(key) < 32:
            return False
        expected = hmac.new(key, f"kleis-grant:{app}:{body}".encode(), hashlib.sha256).hexdigest()
        # Zuerst die Signatur, erst danach den Inhalt auswerten
        if not hmac.compare_digest(signature.encode(), expected.encode()):
            return False
        version, until, _ = body.split(".")
        return version == "v1" and 0 < int(until) - time.time() <= MAX_AHEAD
    except (OSError, ValueError):
        return False
