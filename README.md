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

The interactive product is served at `/`, with the AI endpoint at
`/api/operations`. The Vercel endpoint is a dependency-free Node function; the
local Python development server continues to expose the same endpoint. In
Vercel project environment variables, add
`GROQ_API_KEY` and optionally set `GROQ_MODEL=llama-3.1-8b-instant`.
The browser never receives this key. For local work, add the same variable to
your ignored `.env` file. Rotate any API key that has been pasted into a chat
or committed to a file.

The repository also contains a larger local FastAPI backend. It is deliberately
excluded from this Vercel showcase deployment via `.vercelignore`; otherwise
Vercel auto-detects `app/main.py` and attempts to load the OCR stack.

## Run the showcase locally

```bash
node server.js
```

Open `http://localhost:3000`. This Node server serves the product and the Groq
endpoint. The former Python backend now lives under `python_backend/` and is
not part of the showcase deployment.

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
