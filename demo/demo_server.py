"""
Local development server for the Ralixar EXIM operations interface.

Runs the REAL models and solver on whatever inputs you enter in the page:
  * E12 ETA         -> real LightGBM quantile regressors (trained at startup)
  * E12 congestion  -> real LightGBM regressor (trained at startup)
  * E10 routing     -> the actual app/routing deterministic graph solver
  * E10 VRP         -> the actual OR-Tools VRP solver from app/routing

Run:
    python demo/demo_server.py
Then open http://localhost:8000 in a browser. Inputs are generated live, not
precomputed. If you instead just double-click the .html file, it falls back to the
in-browser JavaScript so it still works offline.
"""
import json, os, sys, types, random, math
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HTML = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ralixar_demo.html")
load_dotenv(os.path.join(ROOT, ".env"))

# Import the real routing solver without triggering app/__init__ or the API chain.
for _name, _sub in [("app", "python_backend/app"), ("app.routing", "python_backend/app/routing"), ("app.routing.solver", "python_backend/app/routing/solver")]:
    _m = types.ModuleType(_name); _m.__path__ = [os.path.join(ROOT, _sub)]; sys.modules[_name] = _m
from app.routing.solver.base import NetworkLeg, RouteGraph, VrpStop, VrpVehicle
from app.routing.solver.graph import GraphRouteSolver
from app.routing.solver import factory

from lightgbm import LGBMRegressor

# ---------------- real LightGBM models (trained on startup) ----------------
MODES = ["OCEAN", "AIR", "RAIL", "ROAD"]
PRIOR = {"OCEAN": {30: 432, 40: 408, 50: 384, 60: 216}, "AIR": {30: 48, 40: 24, 50: 12, 60: 8},
         "RAIL": {30: 72, 40: 66, 50: 60, 60: 30}, "ROAD": {30: 20, 40: 16, 50: 14, 60: 8}}
WF = {0: 1.0, 1: 1.05, 2: 1.10, 3: 1.15, 4: 1.10, 5: 0.90, 6: 0.85}
BASE = datetime(2026, 8, 8, tzinfo=timezone.utc)
CARRIER = datetime(2026, 8, 25, 12, tzinfo=timezone.utc)


def eta_feat(mode, seq, events):
    return [1.0 if mode == m else 0.0 for m in MODES] + [float(seq), seq / 80.0, float(events)]


def cong_feat(median, wd, samples):
    a = 2 * math.pi * (wd % 7) / 7.0
    return [float(median), math.sin(a), math.cos(a), float(samples)]


def train_eta():
    rng = random.Random(1); X, y = [], []
    for _ in range(3000):
        mode = rng.choice(MODES); seq = rng.choice([30, 40, 50, 60]); ev = rng.randint(1, 6)
        X.append(eta_feat(mode, seq, ev)); y.append(PRIOR[mode][seq] * rng.uniform(0.75, 1.3))
    models = {}
    for tag, a in (("q10", 0.1), ("q50", 0.5), ("q90", 0.9)):
        m = LGBMRegressor(objective="quantile", alpha=a, n_estimators=200, num_leaves=31,
                          learning_rate=0.05, min_child_samples=20, verbosity=-1)
        m.fit(X, y); models[tag] = m
    return models


def train_cong():
    rng = random.Random(2); X, y = [], []
    for _ in range(3000):
        latent = rng.uniform(24, 160); wd = rng.randint(0, 6); samp = rng.randint(0, 30)
        X.append(cong_feat(latent * rng.uniform(0.85, 1.15), wd, samp))
        y.append(latent * WF[wd] * rng.uniform(0.85, 1.15))
    m = LGBMRegressor(objective="regression", n_estimators=200, num_leaves=31,
                      learning_rate=0.05, min_child_samples=20, verbosity=-1)
    m.fit(X, y); return m


print("Training LightGBM models...", flush=True)
ETA = train_eta(); CONG = train_cong()
print("Models ready.", flush=True)

# Routing network (same as the page), solved by the REAL solver.
NET = [NetworkLeg("l1", "P", "Q", "ROAD", 8000, 4, .90), NetworkLeg("l2", "P", "I", "RAIL", 5000, 10, .85),
       NetworkLeg("l3", "I", "D", "OCEAN", 30000, 60, .80), NetworkLeg("l4", "Q", "D", "OCEAN", 35000, 48, .92)]
COORD = {"P": (18.52, 73.86), "Q": (18.95, 72.95), "I": (18.92, 72.96), "Panvel": (18.99, 73.11)}


def fmt(dt): return dt.strftime("%d %b %Y")


# ---------------- request handlers ----------------
def api_eta(b):
    mode = b.get("mode", "OCEAN"); seq = int(b.get("seq", 60)); ev = int(b.get("events", 4))
    anchor = BASE + timedelta(days=float(b.get("anchorDays", 6)))
    q10 = float(ETA["q10"].predict([eta_feat(mode, seq, ev)])[0])
    q50 = float(ETA["q50"].predict([eta_feat(mode, seq, ev)])[0])
    q90 = float(ETA["q90"].predict([eta_feat(mode, seq, ev)])[0])
    lo, mid, hi = sorted([q10, q50, q90])
    eta = anchor + timedelta(hours=mid)
    var_h = round((eta - CARRIER).total_seconds() / 3600)
    conf = int(max(20, min(95, 100 - (hi - lo) / max(mid, 1) * 40 + (ev - 1) * 4)))
    return {"engine": "LightGBM quantile", "etaFmt": fmt(eta),
            "bandFmt": f"band {fmt(anchor + timedelta(hours=lo))} to {fmt(anchor + timedelta(hours=hi))}",
            "confText": f"{conf}% confidence", "quantText": f"{round(lo)} / {round(mid)} / {round(hi)} h",
            "carrFmt": fmt(CARRIER), "disagree": abs(var_h) > 24, "varH": var_h,
            "narr_eta": fmt(eta), "narr_lo": fmt(anchor + timedelta(hours=lo)), "narr_hi": fmt(anchor + timedelta(hours=hi))}


def api_cong(b):
    wd = int(b.get("weekday", 3)); median = float(b.get("median", 60)); samp = int(b.get("samples", 12))
    pred = float(CONG.predict([cong_feat(median, wd, samp)])[0])
    level = "LOW" if pred <= 48 else "MODERATE" if pred <= 96 else "HIGH" if pred <= 168 else "SEVERE"
    conf = int(45 + min(samp / 10, 1) * 45) if samp else 25
    return {"engine": "LightGBM regression", "dwellv": f"{pred:.1f}", "level": level,
            "confText": f"{conf}% confidence", "basis": f"median dwell {median:.0f} h, weekday factor {WF[wd]:.2f}, {samp} samples"}


def api_route(b):
    modes = set(b.get("modes", ["ROAD", "RAIL", "OCEAN"]))
    cut = set(b.get("cut", []))
    legs = [l for l in NET if l.mode in modes and l.leg_id not in cut]
    opts = GraphRouteSolver().solve_options(RouteGraph(legs), "P", "D") if legs else {}
    out = []
    for label, p in opts.items():
        out.append({"label": label, "cost": round(p.total_cost), "hrs": round(p.total_transit_hours, 1),
                    "rel": round(p.reliability_score, 3),
                    "path": [{"id": l.leg_id, "mode": l.mode} for l in p.legs]})
    return {"solver": "deterministic-graph-dijkstra", "options": out}


def api_vrp(b):
    depot = VrpStop("Q", *COORD["Q"])
    stops = [VrpStop("Pune Plant", *COORD["P"], demand=4, tw_end_min=600, service_min=20),
             VrpStop("Dronagiri ICD", *COORD["I"], demand=3, tw_end_min=400, service_min=15),
             VrpStop("Panvel DC", *COORD["Panvel"], demand=2, tw_end_min=500, service_min=15)]
    veh = [VrpVehicle("TRK1", capacity=10, max_hours=10, driver_ref="DRV1")]
    solver = factory.get_vrp_solver()
    res = solver.solve(depot, stops, veh)
    base = datetime(2026, 9, 1, 8, tzinfo=timezone.utc)
    rows = []
    for rt in res.routes:
        for i, s in enumerate(rt.stops):
            eta = base + timedelta(minutes=float(s.get("eta_min", 0)))
            rows.append({"seq": i + 1, "stop": s["node_id"], "load": s["demand"], "eta": eta.strftime("%H:%M")})
        meta = {"km": rt.total_distance_km, "h": rt.total_time_hours}
    return {"solver": res.solver, "rows": rows, "meta": (meta if res.routes else {"km": 0, "h": 0}),
            "unassigned": res.unassigned}


def api_operations(b):
    """Small, bounded Groq call for local operation of the same Vercel feature."""
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("Operations copilot is not configured. Set GROQ_API_KEY in the server environment.")
    context = str(b.get("context", ""))[:8000]
    if not context:
        raise RuntimeError("Operational context is required.")
    payload = {
        "model": os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"), "temperature": 0.2, "max_tokens": 550,
        "messages": [
            {"role": "system", "content": "You are Ralixar Operations Copilot for E10 route planning and E12 predictive tracking. Use only supplied facts. Provide a concise decision-ready assessment with priority, situation, recommended actions (max 4), risks, and one data gap. Never claim real-time access, execute actions, call this a simulation, or invent events."},
            {"role": "user", "content": f"Module: {str(b.get('module', 'operations')).upper()}\\nOperational context:\\n{context}\\n\\nQuestion: {str(b.get('question', 'What should the operations team do next?'))[:1000]}"},
        ],
    }
    request = Request("https://api.groq.com/openai/v1/chat/completions", data=json.dumps(payload).encode(),
                      headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, method="POST")
    try:
        with urlopen(request, timeout=20) as response:
            result = json.loads(response.read())
        return {"answer": result["choices"][0]["message"]["content"].strip(), "model": payload["model"],
                "usage": {"total_tokens": result.get("usage", {}).get("total_tokens")}}
    except HTTPError as error:
        raise RuntimeError(f"AI provider returned HTTP {error.code}. Please try again shortly.") from error
    except (URLError, KeyError, ValueError) as error:
        raise RuntimeError("Operations copilot is temporarily unavailable.") from error


ROUTES = {"/api/eta": api_eta, "/api/congestion": api_cong, "/api/route": api_route, "/api/vrp": api_vrp,
          "/api/operations": api_operations}


class H(BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body if isinstance(body, bytes) else body.encode("utf-8"))

    def do_OPTIONS(self):
        self._send(204, b"")

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            with open(HTML, "rb") as f:
                self._send(200, f.read(), "text/html; charset=utf-8")
        elif self.path == "/api/health":
            self._send(200, json.dumps({"ok": True, "models": "LightGBM", "vrp": factory.get_vrp_solver().name()}))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        fn = ROUTES.get(self.path)
        if not fn:
            return self._send(404, json.dumps({"error": "not found"}))
        n = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(n) or b"{}")
        try:
            self._send(200, json.dumps(fn(body)))
        except Exception as e:
            self._send(500, json.dumps({"error": str(e)}))

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = 8000
    print(f"Ralixar Operations on http://localhost:{port}  (Ctrl+C to stop)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
