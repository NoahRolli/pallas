# Konfiguration für das Journal-Modul
# Komplett getrennt von der pallas-Hauptkonfiguration
# Sicherheitsprinzip: Alle sensiblen Daten bleiben lokal
# Env-Variablen überschreiben Defaults (für Docker-Deployment)

import os
from pathlib import Path

# Pfade
# Journal-DB liegt NICHT in der pallas-DB — komplett separate Datenbank
# Im Docker-Modus wird der Pfad via Env-Variable gesetzt
BASE_DIR = Path(__file__).parent.parent.parent.parent
JOURNAL_DB_PATH = os.environ.get(
    "JOURNAL_DB_PATH", str(BASE_DIR / "journal.db")
)
JOURNAL_DATABASE_URL = f"sqlite:///{JOURNAL_DB_PATH}"

# Argon2id Parameter für Passwort-Hashing
# Hohe Werte = langsamer aber sicherer gegen Brute-Force
ARGON2_MEMORY_COST = 65536      # 64 MB RAM-Nutzung
ARGON2_TIME_COST = 3            # 3 Iterationen
ARGON2_PARALLELISM = 4          # 4 parallele Threads
ARGON2_HASH_LENGTH = 32         # 256-bit Hash (für AES-256 Key)
ARGON2_SALT_LENGTH = 16         # 128-bit Salt

# AES-256-GCM Verschlüsselung
AES_KEY_LENGTH = 32             # 256-bit Schlüssel
AES_IV_LENGTH = 12              # 96-bit IV (empfohlen für GCM)

# Ollama — EINZIGER erlaubter AI-Provider für Journal
# Primary (MacBook) mit Fallback (lokal) via ollama_connector
# Kein Fallback auf Claude, kein gemeinsamer Code-Pfad
# Env-Variable erlaubt Umschalten zwischen lokal und remote
OLLAMA_PRIMARY_URL = os.environ.get("OLLAMA_PRIMARY_URL", "")
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_CHAT_MODEL = os.environ.get("JOURNAL_OLLAMA_MODEL", "gemma4:26b")  # Für Sentiment, Storylines
OLLAMA_EMBED_MODEL = "bge-m3"     # Für Embeddings/Clustering

# Session-Einstellungen
# AES-Key lebt nur im RAM, wird bei Server-Neustart gelöscht
# Eine Freigabe gilt pro Gerät, bis es sperrt oder die Zeit abläuft
UNLOCK_MAX_HOURS = 12
