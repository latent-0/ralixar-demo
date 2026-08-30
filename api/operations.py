"""Vercel serverless endpoint for the Ralixar operations copilot.

The Groq key is read only on the server from GROQ_API_KEY.  Never expose it in
the browser or commit it to the repository.
"""
import json
import os
from http.server import BaseHTTPRequestHandler
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


MODEL = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
MAX_CONTEXT_CHARS = 8_000

SYSTEM_PROMPT = """You are Ralixar Operations Copilot for international logistics.
You support E10 route planning and E12 predictive shipment tracking. Use only
the operational facts supplied. Do not claim to call carriers, execute bookings,
or have real-time access beyond those facts. Give a concise decision-ready
assessment with: priority, situation, recommended actions (max 4), risks, and
one question or data gap. Quantify only from supplied values. Never call this a
simulation or invent an event."""


class handler(BaseHTTPRequestHandler):
    def _send(self, status, payload):
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_POST(self):
        if not os.getenv("GROQ_API_KEY"):
            return self._send(503, {"error": "Operations copilot is not configured. Set GROQ_API_KEY on the server."})
        try:
            size = min(int(self.headers.get("Content-Length", "0")), MAX_CONTEXT_CHARS)
            body = json.loads(self.rfile.read(size) or b"{}")
        except (ValueError, TypeError):
            return self._send(400, {"error": "Invalid request body."})

        module = str(body.get("module", "operations")).upper()
        context = str(body.get("context", "")).strip()[:MAX_CONTEXT_CHARS]
        question = str(body.get("question", "What should the operations team do next?")).strip()[:1_000]
        if not context:
            return self._send(400, {"error": "Operational context is required."})

        request_body = {
            "model": MODEL,
            "temperature": 0.2,
            "max_tokens": 550,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Module: {module}\\nOperational context:\\n{context}\\n\\nQuestion: {question}"},
            ],
        }
        request = Request(
            "https://api.groq.com/openai/v1/chat/completions",
            data=json.dumps(request_body).encode("utf-8"),
            headers={"Authorization": f"Bearer {os.environ['GROQ_API_KEY']}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=20) as response:
                result = json.loads(response.read())
            answer = result["choices"][0]["message"]["content"].strip()
            usage = result.get("usage", {})
            return self._send(200, {"answer": answer, "model": MODEL, "usage": {"total_tokens": usage.get("total_tokens")}})
        except HTTPError as error:
            # Avoid passing provider payloads to the browser; they can include implementation detail.
            return self._send(502, {"error": f"AI provider returned HTTP {error.code}. Please try again shortly."})
        except (URLError, KeyError, ValueError):
            return self._send(502, {"error": "Operations copilot is temporarily unavailable."})

    def log_message(self, *_args):
        pass
