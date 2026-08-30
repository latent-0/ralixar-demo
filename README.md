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

This project is configured as a clean Vite + React app with a Vercel serverless
API route for the Groq-powered operations brief.

The browser calls `/api/operations`, while the API key remains server-side.
Set `GROQ_API_KEY` in Vercel project environment variables, and optionally set
`GROQ_MODEL=meta-llama/llama-prompt-guard-2-22m`.

The larger Python backend under `python_backend/` is intentionally excluded from
this Vercel deployment and remains a separate local/back-end service.

## Run the app locally

```bash
npm install
npm run dev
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
