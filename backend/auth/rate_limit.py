# Rate-Limiting für Passwort-Eingaben (im RAM, pro Schlüssel)

import time

from fastapi import HTTPException


class RateLimiter:
    """Zählt Fehlversuche in einem Zeitfenster"""

    def __init__(self):
        self._failed: dict[str, list[float]] = {}

    def check(self, key: str, max_attempts: int = 5, minutes: int = 15) -> None:
        """Wirft 429, wenn es zu viele Fehlversuche gab"""
        cutoff = time.time() - minutes * 60
        recent = [t for t in self._failed.get(key, []) if t > cutoff]
        if recent:
            self._failed[key] = recent
        else:
            self._failed.pop(key, None)
        if len(recent) >= max_attempts:
            raise HTTPException(
                status_code=429,
                detail=f"Zu viele Fehlversuche. Warte {minutes} Minuten.",
            )

    def record_failure(self, key: str) -> None:
        self._failed.setdefault(key, []).append(time.time())

    def reset(self, key: str) -> None:
        self._failed.pop(key, None)
