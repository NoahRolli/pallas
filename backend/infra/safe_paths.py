# Sichere Pfade — Namen von aussen dürfen nie aus ihrem Ordner herausführen

from pathlib import Path


def resolve_inside(base: Path, relative: str) -> Path | None:
    """Datei innerhalb von base finden.
    Gibt None zurück, wenn es sie nicht gibt oder sie ausserhalb liegt
    (../, absolute Pfade, Symlinks nach aussen)."""
    try:
        root = base.resolve()
        target = (root / relative).resolve()
        if target.is_relative_to(root) and target.is_file():
            return target
    except (OSError, ValueError):
        pass
    return None


def safe_filename(name: str | None) -> str | None:
    """Nur den reinen Dateinamen behalten — None, wenn nichts Brauchbares bleibt"""
    if not name or "\x00" in name:
        return None
    clean = name.replace("\\", "/").rsplit("/", 1)[-1].strip()
    return None if clean in ("", ".", "..") else clean
