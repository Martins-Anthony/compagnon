import json
import os
import threading

DATA_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
STORE_PATH = os.path.join(DATA_DIR, "store.json")

_lock = threading.Lock()


def _default():
    return {
        "profile": {
            "goal": "",
            "level": "",
            "minutes": 15,
            "created_at": None,
            "api_key": None,
            "model": "mistral-small-latest",
            "provider_url": "https://api.mistral.ai/v1",
        },
        "cards": [],
        "lessons": [],
        "messages": [],
        "days": {},
        "meta": {
            "seeded": False,
            "onboarding_step": 0,
            "awaiting": None,
            "awaiting_card": None,
            "review_queue": [],
        },
    }


def load():
    with _lock:
        if not os.path.exists(STORE_PATH):
            return _default()
        with open(STORE_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        d = _default()
        for k, v in data.items():
            if isinstance(v, dict) and isinstance(d.get(k), dict):
                d[k].update(v)
            else:
                d[k] = v
        prof = d["profile"]
        if prof.get("provider_url") == "https://api.openai.com/v1" and prof.get("model") == "gpt-4o-mini":
            prof["provider_url"] = "https://api.mistral.ai/v1"
            prof["model"] = "mistral-small-latest"
        return d


def save(state):
    with _lock:
        os.makedirs(DATA_DIR, exist_ok=True)
        tmp = STORE_PATH + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False, indent=1)
        os.chmod(tmp, 0o600)
        os.replace(tmp, STORE_PATH)


def reset():
    with _lock:
        if os.path.exists(STORE_PATH):
            os.remove(STORE_PATH)
