# Auth-Config laden und prüfen
# Regel: Fehlt oder stimmt etwas nicht, wird abgelehnt — nie durchgelassen.
# Einzige Ausnahme ist der ausdrückliche Dev-Modus auf dem MacBook.

import json
import os
from pathlib import Path

DEFAULT_CONFIG_PATH = "/etc/olymp/auth.json"
MIN_SECRET_LENGTH = 32


class AuthConfigError(RuntimeError):
    """auth.json fehlt oder ist unbrauchbar"""


def config_path() -> Path:
    """Pfad zur auth.json — im Docker über AUTH_CONFIG_PATH gesetzt"""
    return Path(os.environ.get("AUTH_CONFIG_PATH", DEFAULT_CONFIG_PATH))


def is_dev_mode() -> bool:
    """Login nur aus, wenn PALLAS_DEV_NO_AUTH=1 bewusst gesetzt ist.
    Wirkt nie, sobald AUTH_CONFIG_PATH gesetzt ist (Docker/Olymp)
    oder eine auth.json existiert."""
    return (
        os.environ.get("PALLAS_DEV_NO_AUTH") == "1"
        and "AUTH_CONFIG_PATH" not in os.environ
        and not config_path().exists()
    )


def load_auth_config() -> dict:
    """auth.json laden und prüfen — wirft AuthConfigError bei jedem Mangel.
    Fehlertexte enthalten nie Werte aus der Datei."""
    path = config_path()
    try:
        config = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        raise AuthConfigError(f"{path} fehlt oder ist nicht lesbar") from None

    if not isinstance(config, dict):
        raise AuthConfigError(f"{path} hat das falsche Format")
    secret = config.get("jwt_secret")
    if not isinstance(secret, str) or len(secret) < MIN_SECRET_LENGTH:
        raise AuthConfigError(
            f"jwt_secret fehlt oder ist kürzer als {MIN_SECRET_LENGTH} Zeichen"
        )
    dashboard = config.get("dashboard")
    stored = dashboard.get("password_hash") if isinstance(dashboard, dict) else None
    if not isinstance(stored, str) or not stored.startswith("$2"):
        raise AuthConfigError("dashboard.password_hash ist kein bcrypt-Hash")
    return config


def check_auth_at_startup() -> None:
    """Beim Start aufrufen — bricht ab, wenn der Login nicht möglich wäre"""
    if is_dev_mode():
        print("[auth] WARNUNG: Dev-Modus, Pallas läuft ohne Login")
        return
    load_auth_config()
