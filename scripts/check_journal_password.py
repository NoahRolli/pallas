"""Prüft lokal, ob ein Passwort zum Tagebuch passt.

Aufruf: python scripts/check_journal_password.py
Liest nur die Hash-Datei. Nichts wird angezeigt, gespeichert oder verschickt.
"""
from getpass import getpass
from pathlib import Path

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

HASH_FILE = Path(__file__).parents[1] / "backend/journal/journal_password.hash"


def matches(stored: str, password: str) -> bool:
    try:
        return PasswordHasher().verify(stored, password)
    except VerifyMismatchError:
        return False


def main() -> None:
    stored = HASH_FILE.read_text().strip()
    print("Tagebuch-Passwort testen. Leere Eingabe beendet.")
    while password := getpass("Passwort (unsichtbar): "):
        if matches(stored, password):
            print("[ok] Dieses Passwort passt.")
            return
        if password != password.strip() and matches(stored, password.strip()):
            print("[ok] Passt, aber ohne Leerzeichen am Anfang oder Ende.")
            return
        print("[x] Passt nicht.")


if __name__ == "__main__":
    main()
