# Pallas

A private second brain. Pallas collects documents, notes, calendar entries and
a journal in one app, links them in a knowledge graph and answers questions
about them, with sources.

It runs on my own server. AI models run locally through Ollama; a cloud model
can be switched on for everything except the journal.

![Pallas archive with sample data](docs/images/archive.png)

> **A complete rework is coming soon.** Pallas is a solo project that has grown
> over many months. This version works and is in daily use, but the structure
> and the interface will be rebuilt from the ground up.

## What it does

| Module | Purpose |
|---|---|
| **Archive** | Folders and documents (PDF, Word, PowerPoint, Excel, Markdown, images with OCR), with AI summaries and key terms |
| **Notes** | Rich text with `[[wiki links]]`, backlinks, quick switcher and link suggestions |
| **Metis** | 3D knowledge graph: concepts are the nodes, not files. Links and clusters are found automatically |
| **Ontology** | Relations between concepts. The AI suggests, I confirm or reject, and rejected ones serve as negative examples |
| **Delphi** | Chat with the collected knowledge. Answers cite their sources and mark what is not covered by them |
| **Calendar** | Recurring events, iCloud sync, sport and Git activity |
| **Journal** | Encrypted diary with its own database and local-only AI |

The Metis graph shares its name with my voice assistant
[Metis](https://github.com/NoahRolli/metis). They are separate projects.

## Privacy

- The journal is encrypted with AES-256-GCM. The key is derived from the
  password with Argon2id and lives only in memory. Each device is unlocked
  separately, for 12 hours at most.
- Journal AI has no cloud provider: it only talks to Ollama.
- The databases lie on a LUKS-encrypted drive. The server is reachable from
  outside only through WireGuard.
- The repository contains no data and no secrets. See [docs/SECURITY.md](docs/SECURITY.md).

## How the AI is used

Each page can use its own provider: Ollama on the laptop, Ollama on the server
or Groq. If Groq is offline or at its limit, Ollama takes over. Generated texts
show which model wrote them.

Embeddings are used to group documents and conversations by topic and to find
the passages that Delphi answers from.

## Tech stack

| Part | Technology |
|---|---|
| Backend | Python, FastAPI, SQLAlchemy, SQLite |
| Frontend | React 19, TypeScript, Vite, Tailwind CSS 4 |
| Graphs | Three.js (3D), React Flow (2D) |
| Editor | TipTap |
| AI | Ollama, Groq |
| Hosting | Docker on a self-hosted Ubuntu server ([server-docs](https://github.com/nous-infra/server-docs)) |

## Run it locally

Requires Python 3.12+, Node.js 20+ and [Ollama](https://ollama.com).
[Tesseract](https://github.com/tesseract-ocr/tesseract) is optional, for OCR.

```bash
git clone https://github.com/NoahRolli/pallas.git
cd pallas
python3 -m venv .venv && source .venv/bin/activate
pip install -r backend/requirements.txt
PALLAS_DEV_NO_AUTH=1 uvicorn backend.main:app --reload
```

In a second terminal:

```bash
cd pallas/frontend
npm install
npm run dev
```

More details: [documentation](https://noahrolli.github.io/pallas/)

## Copyright

© 2026 Noah Rolli. All rights reserved. The code is public so that you can read
it. Please ask me before you copy, change or use it.
