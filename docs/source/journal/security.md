# Journal Security

## Encryption

- **Password hashing:** Argon2id (memory: 64MB, iterations: 3, parallelism: 4)
- **Data encryption:** AES-256-GCM with unique IV per entry
- **Key management:** AES key exists only in RAM, wiped on lock/restart

## Design Principles

- Password is never stored in plaintext
- No password recovery by design
- Journal database is completely separate from main app
- No code path connects journal to Claude API
- Ollama availability check on startup

## When the Journal Locks

Unlocking applies only to the device (login session) that entered the password.

- Lock button or logout: locks this device
- After 12 hours at most
- Server restart: locks all devices

When the last device is locked, the key is removed from memory.
Five wrong passwords block unlocking for 15 minutes.
