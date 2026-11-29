import json
import os
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import store
from coach import add_card, add_message, grade_current, next_lesson, plan_text, reply, stats, test_llm, today_str

BASE = os.path.dirname(os.path.abspath(__file__))
STATIC = os.path.join(BASE, "static")

MIME = {
    ".html": "text/html; charset=utf-8",
    ".js": "text/javascript; charset=utf-8",
    ".css": "text/css; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
}

GREETING = (
    "👋 Salut ! Je suis Compagnon, ton coach d'apprentissage et de créativité, 100 % local.\n"
    "Dis-moi : que veux-tu apprendre ou créer ?"
)


def public_state(state):
    p = dict(state["profile"])
    key_set = bool(p.get("api_key"))
    p.pop("api_key", None)
    p["api_key_set"] = key_set
    awaiting_q = None
    if state["meta"].get("awaiting") == "review":
        cid = state["meta"].get("awaiting_card")
        c = next((c for c in state["cards"] if c["id"] == cid), None)
        awaiting_q = c["q"] if c else None
    return {
        "profile": p,
        "stats": stats(state),
        "plan": (plan_text(state)
                 if state["profile"].get("goal") and state["meta"].get("onboarding_step", 0) >= 3
                 else None),
        "messages": state["messages"][-200:],
        "awaiting": state["meta"].get("awaiting"),
        "awaiting_card": awaiting_q,
        "review_left": len(state["meta"].get("review_queue") or []),
        "lessons": [{"n": l.get("n"), "title": l.get("title")} for l in state.get("lessons", [])],
        "today": today_str(),
    }


def ensure_seeded(state):
    if not state["meta"].get("seeded"):
        state["meta"]["seeded"] = True
        add_message(state, "assistant", GREETING)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, body, code=200, ctype="application/json; charset=utf-8", headers=None):
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, code=200, headers=None):
        self._send(json.dumps(obj, ensure_ascii=False).encode("utf-8"), code, headers=headers)

    def _body(self):
        n = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(n) if n else b"{}"
        return json.loads(raw.decode("utf-8") or "{}")

    def _file(self, name):
        path = os.path.join(STATIC, name)
        if not os.path.isfile(path):
            return self._json({"error": "not found"}, 404)
        ctype = MIME.get(os.path.splitext(name)[1], "application/octet-stream")
        with open(path, "rb") as f:
            self._send(f.read(), 200, ctype)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/api/health":
            return self._json({"ok": True})
        if path == "/api/state":
            state = store.load()
            ensure_seeded(state)
            store.save(state)
            return self._json(public_state(state))
        if path == "/api/export":
            state = store.load()
            state["profile"].pop("api_key", None)
            body = json.dumps(state, ensure_ascii=False, indent=1).encode("utf-8")
            return self._send(body, 200, "application/json; charset=utf-8",
                              {"Content-Disposition": "attachment; filename=compagnon-export.json"})
        if path in ("/", "/index.html"):
            return self._file("index.html")
        if path.startswith("/static/"):
            name = path[len("/static/"):]
            if not name or "/" in name or ".." in name:
                return self._json({"error": "bad path"}, 403)
            return self._file(name)
        return self._json({"error": "not found"}, 404)

    def do_POST(self):
        path = urlparse(self.path).path
        body = self._body()
        if path == "/api/message":
            text = str(body.get("text", "")).strip()
            if not text:
                return self._json({"error": "empty"}, 400)
            state = store.load()
            ensure_seeded(state)
            if text.lower() == "reset":
                store.reset()
                state = store.load()
                ensure_seeded(state)
                store.save(state)
                return self._json({"reply": "🔄 Tout est remis à zéro.\n\n" + GREETING,
                                   "state": public_state(state)})
            add_message(state, "user", text)
            out = reply(state, text)
            add_message(state, "assistant", out)
            store.save(state)
            return self._json({"reply": out, "state": public_state(state)})
        if path == "/api/profile":
            state = store.load()
            p = state["profile"]
            old_goal = p.get("goal", "")
            for k in ("goal", "level", "model", "provider_url"):
                if k in body and body[k] is not None:
                    p[k] = str(body[k]).strip()
            if "minutes" in body:
                try:
                    p["minutes"] = max(5, int(body["minutes"]))
                except (TypeError, ValueError):
                    pass
            if "api_key" in body:
                v = body["api_key"]
                if v == "CLEAR":
                    p["api_key"] = None
                elif v:
                    p["api_key"] = str(v).strip()
            if p.get("goal") and p.get("goal") != old_goal and state["meta"].get("onboarding_step", 0) >= 3:
                out = next_lesson(state)
                add_message(state, "assistant", "🎯 Nouvel objectif noté ! Voici ta première leçon :\n\n" + out)
            store.save(state)
            return self._json({"ok": True, "state": public_state(state)})
        if path == "/api/test-key":
            state = store.load()
            ok, msg = test_llm(state)
            return self._json({"ok": ok, "detail": msg})
        if path == "/api/card":
            q = str(body.get("q", "")).strip()
            a = str(body.get("a", "")).strip()
            if not q or not a:
                return self._json({"error": "q et a requis"}, 400)
            state = store.load()
            add_card(state, q, a)
            store.save(state)
            return self._json({"ok": True, "state": public_state(state)})
        if path == "/api/grade":
            state = store.load()
            out = grade_current(state, str(body.get("grade", "")))
            if out is None:
                return self._json({"error": "hors révision"}, 400)
            store.save(state)
            return self._json({"reply": out, "state": public_state(state)})
        if path == "/api/reset":
            store.reset()
            state = store.load()
            ensure_seeded(state)
            store.save(state)
            return self._json({"ok": True, "state": public_state(state)})
        return self._json({"error": "not found"}, 404)


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    print(f"Compagnon tourne sur http://127.0.0.1:{port} (Ctrl+C pour arrêter)", flush=True)
    webbrowser.open(f"http://127.0.0.1:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
