# Welches angemeldete Gerät stellt die aktuelle Anfrage?
# Die Auth-Middleware setzt die ID, tiefer liegender Code liest sie.
# Standard ist None — ohne geprüfte Anmeldung gibt es keinen Zugriff.

from contextvars import ContextVar

DEV_SESSION = "dev"

_session_id: ContextVar[str | None] = ContextVar("session_id", default=None)


def set_session_id(session_id: str | None) -> None:
    _session_id.set(session_id)


def current_session_id() -> str | None:
    return _session_id.get()
