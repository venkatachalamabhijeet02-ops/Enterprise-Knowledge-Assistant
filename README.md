# Enterprise Knowledge Assistant

A production-style GenAI full-stack app: employees upload company PDFs, ask questions in natural language, and get RAG-grounded answers with citations.

**Tech stack:** React + TypeScript · FastAPI · PostgreSQL · ChromaDB · OpenAI Embeddings

Phases **1–6** are implemented (foundation through RAG chat with history and citations). AWS deployment is next.

---

## Project structure

```
├── backend/          # FastAPI API (Python)
├── frontend/         # React UI (TypeScript)
├── docker-compose.yml
└── README.md
```

---

## Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (for PostgreSQL)
- Python 3.11+
- Node.js 18+ and npm

---

## 1. Start PostgreSQL

From the project root:

```bash
docker compose up -d
```

Check that the container is healthy:

```bash
docker compose ps
```

---

## 2. Backend setup

```bash
cd backend
python -m venv venv

# Windows PowerShell
.\venv\Scripts\Activate.ps1

# macOS / Linux
# source venv/bin/activate

pip install -r requirements.txt
copy .env.example .env
# On macOS/Linux: cp .env.example .env

alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API docs: http://localhost:8000/docs

**Health checks:**

- `GET http://localhost:8000/api/v1/health`
- `GET http://localhost:8000/api/v1/health/db`

---

## 3. Frontend setup

In a new terminal:

```bash
cd frontend
npm install
copy .env.example .env
# On macOS/Linux: cp .env.example .env

npm run dev
```

Open http://localhost:5173 — the home page shows API and database status.

---

## 4. Phase 2 — Authentication (try it)

1. **Register** at http://localhost:5173/register (password min 8 characters).
2. You are logged in automatically and redirected to **Dashboard**.
3. **Logout** from the header, then **Login** again at `/login`.
4. Visiting `/dashboard` while logged out redirects to `/login`.

**API endpoints:**

| Method | URL | Auth |
|--------|-----|------|
| POST | `/api/v1/auth/register` | Public |
| POST | `/api/v1/auth/login` | Public |
| GET | `/api/v1/auth/me` | Bearer JWT |
| GET | `/api/v1/users` | Bearer JWT |

**Test with curl:**

```bash
# Register
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"you@company.com\",\"password\":\"secret123\",\"full_name\":\"You\"}"

# Login (save access_token from response)
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"email\":\"you@company.com\",\"password\":\"secret123\"}"

# Me (replace TOKEN)
curl http://localhost:8000/api/v1/auth/me \
  -H "Authorization: Bearer TOKEN"
```

Set a strong `JWT_SECRET` in `backend/.env` before any real deployment.

---

## 5. Phase 3 — PDF upload (try it)

1. **Log in** and open **Dashboard**.
2. Choose a **PDF file** and click **Upload**.
3. Your documents appear in the list (filename, size, date).
4. Each user only sees **their own** documents.
5. **Delete** removes both the file on disk and the database record.

**API endpoints (all require Bearer JWT):**

| Method | URL | Description |
|--------|-----|-------------|
| POST | `/api/v1/documents` | Upload PDF (`multipart/form-data`, field `file`) |
| GET | `/api/v1/documents` | List current user's documents |
| GET | `/api/v1/documents/{id}` | Get one document's metadata |
| DELETE | `/api/v1/documents/{id}` | Delete document |

Files are stored under `backend/uploads/{user_id}/`. Max size default: **10 MB** (`MAX_UPLOAD_SIZE_MB` in `.env`).

After pulling Phase 3 code, run:

```bash
cd backend
pip install -r requirements.txt
alembic upgrade head
```

---

## 6. Phase 4 — PDF indexing & semantic search (try it)

After upload, each PDF is **automatically indexed** in the background:

1. **Extract text** from the PDF (`pypdf`)
2. **Chunk** text into overlapping segments
3. **Embed** chunks with OpenAI (`text-embedding-3-small`)
4. **Store** vectors in **ChromaDB** (local folder `backend/chroma_data/`)

### Setup

Add your OpenAI key to `backend/.env`:

```env
OPENAI_API_KEY=sk-your-key-here
```

Then install new dependencies and run the migration:

```bash
cd backend
pip install -r requirements.txt
alembic upgrade head
```

Restart the backend if it is already running.

### Try it

1. **Log in** → **Dashboard** → upload a text-based PDF (not a scanned image-only PDF).
2. Watch the status badge: **Queued** → **Indexing…** → **Indexed** (with chunk count).
3. Use **Search your documents** — e.g. ask a question related to the PDF content.
4. Results show matching **chunks** with a relevance score (Phase 4 test; Phase 5 adds chat).
5. If indexing **Failed**, click **Reindex** after fixing the issue (usually missing/invalid API key).

**New API endpoints (Bearer JWT):**

| Method | URL | Description |
|--------|-----|-------------|
| POST | `/api/v1/documents/search` | Semantic search `{ "query": "...", "top_k": 5 }` |
| POST | `/api/v1/documents/{id}/reindex` | Rebuild embeddings for one document |

Document responses now include `index_status`, `chunk_count`, and `index_error`.

Vectors are scoped per user — you only search your own documents.

---

## 7. Phase 5 — RAG chat (try it)

Ask natural-language questions; the API retrieves relevant PDF chunks and generates an answer with OpenAI.

**Flow:**

1. Your question is embedded and matched against ChromaDB (Phase 4).
2. Top chunks are sent to the LLM as context.
3. The model answers using only that context.

1. **Log in** → upload and index at least one PDF on **Dashboard**.
2. Open **Chat** → **New chat**.
3. Ask e.g. *"What is our refund policy?"*
4. The assistant replies with an answer grounded in your documents.

**API endpoints (Bearer JWT):**

| Method | URL | Description |
|--------|-----|-------------|
| POST | `/api/v1/chat/sessions` | Create a new chat |
| GET | `/api/v1/chat/sessions` | List your chats |
| GET | `/api/v1/chat/sessions/{id}` | Get chat with messages |
| POST | `/api/v1/chat/sessions/{id}/messages` | Ask a question `{ "content": "..." }` |
| DELETE | `/api/v1/chat/sessions/{id}` | Delete a chat |

Requires `OPENAI_API_KEY` and indexed documents (`index_status: indexed`).

---

## 8. Phase 6 — Chat history & citations (try it)

Every Q&A is saved in PostgreSQL. Assistant messages include **source citations** (document name, page, chunk, excerpt, relevance score).

1. Open **Chat** — past conversations appear in the left sidebar.
2. Click a session to reload full history with citations.
3. Under each assistant reply, expand **Sources** to see which PDF chunks were used.
4. **Delete** old chats from the sidebar.

After pulling Phase 5–6 code:

```bash
cd backend
pip install -r requirements.txt
alembic upgrade head
```

---

## Phase roadmap

| Phase | Status | Focus |
|-------|--------|--------|
| 1 | Done | Structure, DB, health checks, UI shells |
| 2 | Done | Register, login, JWT, protected routes |
| 3 | Done | PDF upload + metadata |
| 4 | Done | Text extraction, chunking, embeddings, ChromaDB |
| 5 | Done | RAG chat |
| 6 | Done | Chat history + citations |
| 7+ | Planned | AWS deployment |

---

## Environment variables

See `backend/.env.example` and `frontend/.env.example`. Never commit real `.env` files.
