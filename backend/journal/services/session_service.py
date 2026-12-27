# Journal Session Service
# Verwaltet, welche Geräte das Journal gerade lesen dürfen.
# Der AES-Key lebt NUR im RAM. Freigaben gelten pro Anmeldung (Gerät),
# nicht für alle: Entsperren am Mac öffnet das Journal nirgendwo sonst.
#
# - session_manager.unlock(aes_key) → dieses Gerät freigeben
# - session_manager.lock() → dieses Gerät sperren
# - session_manager.get_key() → Key abrufen, falls dieses Gerät darf
# - is_session_active() → Schneller Check ob entsperrt

import threading
import time

from backend.auth.session_context import current_session_id
from backend.journal.infra.journal_config import UNLOCK_MAX_HOURS


class SessionManager:
    """
    Hält den AES-Key im RAM, solange mindestens ein Gerät freigegeben ist.
    Singleton — es gibt nur eine Instanz (session_manager).
    """

    def __init__(self):
        self._aes_key: bytes | None = None
        self._grants: dict[str, float] = {}  # Session-ID → Ablaufzeit
        self._lock = threading.Lock()

    def _remove_expired(self) -> None:
        """Abgelaufene Freigaben entfernen. Ohne Freigabe kein Key im RAM."""
        now = time.time()
        self._grants = {s: t for s, t in self._grants.items() if t > now}
        if not self._grants:
            self._aes_key = None

    def _purge(self) -> None:
        with self._lock:
            self._remove_expired()

    def unlock(self, aes_key: bytes) -> None:
        """
        Gibt das Journal für das aktuelle Gerät frei, höchstens UNLOCK_MAX_HOURS.
        Wird von auth.py nach erfolgreicher Passwort-Prüfung aufgerufen.
        """
        session_id = current_session_id()
        if session_id is None:
            raise RuntimeError("Keine angemeldete Session.")
        seconds = UNLOCK_MAX_HOURS * 3600
        with self._lock:
            self._aes_key = aes_key
            self._grants[session_id] = time.time() + seconds
        # Key auch dann löschen, wenn nach Ablauf keine Anfrage mehr kommt
        timer = threading.Timer(seconds + 1, self._purge)
        timer.daemon = True
        timer.start()

    def lock(self) -> None:
        """
        Sperrt das Journal für das aktuelle Gerät.
        War es das letzte, wird der AES-Key aus dem RAM entfernt.
        """
        with self._lock:
            self._grants.pop(current_session_id(), None)
            self._remove_expired()

    def get_key(self) -> bytes:
        """
        Gibt den AES-Key zurück, falls das aktuelle Gerät freigegeben ist.

        Raises:
            RuntimeError: Wenn das Journal für dieses Gerät gesperrt ist
        """
        with self._lock:
            self._remove_expired()
            if self._aes_key is None or current_session_id() not in self._grants:
                raise RuntimeError("Journal ist gesperrt.")
            return self._aes_key

    def is_active(self) -> bool:
        """Ist das Journal für das aktuelle Gerät entsperrt?"""
        try:
            self.get_key()
            return True
        except RuntimeError:
            return False


# Globale Instanz — wird von auth.py und entries.py importiert
session_manager = SessionManager()


def is_session_active() -> bool:
    """
    Hilfsfunktion — ruft session_manager.is_active() auf.
    Wird von dependencies.py importiert.
    """
    return session_manager.is_active()
