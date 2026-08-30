# Enterprise EXIM Backend

## Python Version

Python 3.12

---

## Technology Stack

- FastAPI
- PostgreSQL
- SQLAlchemy
- Alembic
- Temporal
- Pydantic
- JWT Authentication
- Loguru
- Pytest
- Groq Operations Copilot (server-side, optional)

## Vercel deployment

This project is intentionally configured as a Vercel-only TanStack application.
The interactive product is served at `/`, with the AI endpoint exposed through
the TanStack server function at `/api/operations`.

In the Vercel project environment variables, add `GROQ_API_KEY` and optionally
set `GROQ_MODEL=llama-3.1-8b-instant`. The browser never receives this key.
For local work, add the same variable to your ignored `.env` file.

The repository contains a larger local Python backend under `python_backend/`,
but it is intentionally excluded from the Vercel showcase deployment via
`.vercelignore` so the app stays fully self-contained on Vercel.

## Run the app locally

```bash
npm install
npm run build
npm run start
```

Open `http://localhost:3000`.

---

## Installation

### Clone Repository

```bash
git clone <repository-url>
```

### Create Virtual Environment

```bash
python -m venv .venv
```

### Activate Virtual Environment

Windows

```bash
.venv\Scripts\activate
```

Linux / Mac

```bash
source .venv/bin/activate
```

### Install Dependencies

```bash
pip install -r requirements.local.txt
```

### Run Application

```bash
uvicorn app.main:app --reload
```

---

## Swagger

```
http://127.0.0.1:8000/docs
```

---

## ReDoc

```
http://127.0.0.1:8000/redoc
```
