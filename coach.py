import json
import re
import time
import urllib.request
from datetime import date, timedelta

BOX_INTERVALS = {1: 1, 2: 2, 3: 4, 4: 7, 5: 15}

GRADES = {
    "facile": "skip", "easy": "skip", "😎": "skip",
    "bien": "next", "good": "next", "ok": "next", "🙂": "next",
    "difficile": "reset", "hard": "reset", "😅": "reset",
}

HELP = (
    "🧰 Commandes disponibles :\n"
    "• « plan » — ton programme du jour\n"
    "• « révise » — révise tes cartes dues (note ensuite : facile / bien / difficile)\n"
    "• « carte: question => réponse » — crée une flashcard\n"
    "• « idée » — un défi créatif du jour\n"
    "• « j'ai travaillé 30 min » — compte tes minutes\n"
    "• « stats » — tes progrès\n"
    "• « résumé » — résumé de ta session\n"
    "• « profil » — voir ton profil\n"
    "• « reset » — tout recommencer"
)

SOCRATIC = [
    "Qu'est-ce qui t'intéresse le plus dans {goal} en ce moment ?",
    "Si tu devais expliquer {goal} à un ami en une phrase, que dirais-tu ?",
    "Quelle est la plus petite étape que tu peux faire aujourd'hui sur {goal} ?",
    "Qu'est-ce qui te bloque le plus avec {goal} aujourd'hui ?",
    "Qu'as-tu appris de nouveau récemment sur {goal} ?",
    "Si tu avais 10 minutes maintenant pour {goal}, tu ferais quoi exactement ?",
    "Quel exemple concret de {goal} as-tu rencontré cette semaine ?",
    "Qu'est-ce qui serait « bien » pour toi dans {goal} d'ici la fin du mois ?",
]

CHALLENGES = [
    "Écris 3 idées sur {goal} en 5 minutes, même les plus bizarres.",
    "Explique un concept de {goal} à voix haute, comme si tu l'enseignais à quelqu'un.",
    "Trouve un lien inattendu entre {goal} et une passion que tu as déjà.",
    "Fais un schéma ou un croquis de ce que tu apprends sur {goal}.",
    "Pose-toi une question sur {goal} à laquelle tu ne sais pas encore répondre.",
    "Enseigne 5 minutes de {goal} à quelqu'un — ou à un miroir.",
    "Lis un seul paragraphe sur {goal} et résume-le en une phrase.",
    "Imagine que {goal} disparaissait demain : qu'est-ce qui manquerait dans ta vie ?",
    "Note une erreur récente liée à {goal} et ce qu'elle t'apprend.",
    "Crée quelque chose de minuscule aujourd'hui avec {goal} : un paragraphe, 10 lignes, 4 mesures…",
    "Quels sont les 3 mots-clés de {goal} que tu retiens aujourd'hui ? Note-les.",
    "Raconte comment tu vois {goal} dans 1 an. Qu'est-ce qui aura changé ?",
    "Trouve un exemple concret de {goal} dans ta vie de tous les jours.",
    "Si tu ne pouvais garder qu'une seule chose de {goal}, laquelle choisirais-tu et pourquoi ?",
    "Dessine ta progression sur {goal} : où en es-tu, où veux-tu aller ?",
    "Invente un exercice ou un mini-projet de 10 minutes sur {goal}.",
]


def today_str():
    return date.today().isoformat()


def day_entry(state, d=None):
    d = d or today_str()
    return state["days"].setdefault(d, {"messages": 0, "minutes": 0})


def add_message(state, role, text):
    state["messages"].append({"role": role, "text": text, "ts": time.time()})
    if len(state["messages"]) > 600:
        state["messages"] = state["messages"][-600:]
    if role == "user":
        day_entry(state)["messages"] += 1


def due_cards(state, d=None):
    d = d or today_str()
    return [c for c in state["cards"] if c.get("due", "9999-99-99") <= d]


def streak(state):
    days = sorted(state["days"].keys())
    s = 0
    expected = date.today()
    for d in reversed(days):
        if d == expected.isoformat():
            s += 1
            expected = expected - timedelta(days=1)
        elif d < expected.isoformat():
            break
    return s


def stats(state):
    cards = state["cards"]
    minutes_total = sum(v.get("minutes", 0) for v in state["days"].values())
    msgs = sum(v.get("messages", 0) for v in state["days"].values())
    by_box = {str(b): sum(1 for c in cards if c.get("box") == b) for b in range(1, 6)}
    return {
        "streak": streak(state),
        "active_days": len(state["days"]),
        "cards": len(cards),
        "due": len(due_cards(state)),
        "minutes": minutes_total,
        "messages": msgs,
        "by_box": by_box,
    }


def challenge_for(state):
    goal = state["profile"].get("goal") or "ton sujet"
    idx = (date.today().timetuple().tm_yday + sum(map(ord, goal))) % len(CHALLENGES)
    return CHALLENGES[idx].replace("{goal}", goal)


def plan_text(state):
    p = state["profile"]
    due = due_cards(state)
    minutes = p.get("minutes", 15)
    rev = min(len(due) * 2, minutes)
    new = max(minutes - rev, 5)
    return "\n".join([
        f"📅 Plan du jour — « {p.get('goal')} » ({minutes} min)",
        f"1. 🔁 Révision : {len(due)} carte(s) dues ({rev} min) → dis « révise »",
        f"2. 🧠 Nouveau : 1 concept sur « {p.get('goal')} » ({new} min)",
        f"3. ✨ Défi créatif : {challenge_for(state)}",
        "Puis dis-moi « j'ai travaillé X min » pour valider ta session ✅",
    ])


def stats_text(state):
    s = stats(state)
    return (
        "📊 Tes progrès :\n"
        f"🔥 Série en cours : {s['streak']} jour(s)\n"
        f"📅 Jours actifs : {s['active_days']}\n"
        f"🃏 Cartes : {s['cards']} au total, {s['due']} à réviser aujourd'hui\n"
        f"⏱️ Temps d'apprentissage : {s['minutes']} min\n"
        f"💬 Messages échangés : {s['messages']}"
    )


def profile_text(state):
    p = state["profile"]
    moteur = "API distante (clé configurée)" if p.get("api_key") else "local hors-ligne"
    return (
        "👤 Profil :\n"
        f"🎯 Objectif : {p.get('goal') or '—'}\n"
        f"📈 Niveau : {p.get('level') or '—'}\n"
        f"⏱️ {p.get('minutes', 15)} min/jour\n"
        f"🤖 Moteur du chat : {moteur} (modifiable dans ⚙️)"
    )


def add_card(state, q, a):
    cid = "c" + str(int(time.time() * 1000)) + str(len(state["cards"]))
    state["cards"].append({
        "id": cid, "q": q, "a": a, "box": 1, "due": today_str(),
        "created": time.time(), "reviews": 0,
    })
    return cid


def _current_card(state):
    cid = state["meta"].get("awaiting_card")
    return next((c for c in state["cards"] if c["id"] == cid), None)


def start_review(state):
    due = due_cards(state)
    if not due:
        return "🎉 Aucune carte à réviser aujourd'hui ! Crée-en une avec « carte: question => réponse »."
    state["meta"]["awaiting"] = "review"
    state["meta"]["review_queue"] = [c["id"] for c in due]
    state["meta"]["awaiting_card"] = due[0]["id"]
    return (
        f"🔁 Révision du jour : {len(due)} carte(s)\n\n"
        f"❓ 1/{len(due)} — {due[0]['q']}\n\n"
        "Réponds à voix haute ou dans ta tête, puis note : « facile », « bien » ou « difficile »."
    )


def grade_current(state, word):
    g = GRADES.get(word.strip().lower())
    card = _current_card(state)
    if g is None or card is None:
        return None
    if g == "reset":
        card["box"] = 1
    elif g == "next":
        card["box"] = min(card["box"] + 1, 5)
    else:
        card["box"] = min(card["box"] + 2, 5)
    card["due"] = (date.today() + timedelta(days=BOX_INTERVALS[card["box"]])).isoformat()
    card["reviews"] += 1
    queue = [q for q in (state["meta"].get("review_queue") or []) if q != card["id"]]
    state["meta"]["review_queue"] = queue
    if queue:
        nxt = next(c for c in state["cards"] if c["id"] == queue[0])
        state["meta"]["awaiting_card"] = nxt["id"]
        return (
            f"✅ Noté « {word} ». Carte suivante ({len(queue)} restante(s)) :\n\n"
            f"❓ {nxt['q']}\n\n(facile / bien / difficile)"
        )
    state["meta"]["awaiting"] = None
    state["meta"]["awaiting_card"] = None
    return f"✅ Révision terminée ! Il te reste {len(due_cards(state))} carte(s) pour plus tard. 💪"


def summarize(state):
    users = [m["text"] for m in state["messages"][-30:] if m["role"] == "user"]
    if not users:
        return "Rien à résumer pour l'instant."
    lines = ["🧾 Résumé de ta session :"] + [f"• {u[:90]}" for u in users[-8:]]
    return "\n".join(lines)


def _parse_int(t, default):
    m = re.search(r"\d+", t)
    return int(m.group(0)) if m else default


def _onboard(state, t):
    p = state["profile"]
    step = state["meta"].get("onboarding_step", 0)
    if step == 0:
        p["goal"] = t
        p["created_at"] = time.time()
        state["meta"]["onboarding_step"] = 1
        return f"Bien noté 🎯 Ton objectif : « {t} ».\nQuel est ton niveau ? (débutant, intermédiaire, avancé…)"
    if step == 1:
        p["level"] = t
        state["meta"]["onboarding_step"] = 2
        return "Parfait. Combien de minutes par jour veux-tu y consacrer ? (ex : 20)"
    p["minutes"] = max(5, _parse_int(t, 15))
    state["meta"]["onboarding_step"] = 3
    return (
        "C'est parti ! 🚀 Voici ton plan du jour :\n\n" + plan_text(state)
        + "\n\nCrée ta première carte : « carte: question => réponse »"
    )


def _make_card(state, t):
    body = t[6:] if t.lower().startswith("carte:") else t
    parts = re.split(r"\s*(?:=>|->|::)\s*", body.strip(), maxsplit=1)
    if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
        return "Format attendu : « carte: ta question => ta réponse »"
    q = parts[0].strip()
    a = parts[1].strip()
    add_card(state, q, a)
    return (
        f"🃏 Carte ajoutée (à réviser aujourd'hui) :\n❓ {q}\n✅ {a}\n\n"
        "Dis « révise » pour lancer la révision."
    )


def _coach_reply(state, t):
    p = state["profile"]
    n = sum(1 for m in state["messages"] if m["role"] == "user")
    out = SOCRATIC[n % len(SOCRATIC)].replace("{goal}", p.get("goal") or "ton objectif")
    if len(t) > 40 and "?" not in t:
        out += "\n\n💡 Retiens l'essentiel en carte : « carte: question => réponse »"
    return out


def handle(state, text):
    t = text.strip()
    low = t.lower()
    meta = state["meta"]
    p = state["profile"]

    if meta.get("awaiting") == "review":
        if GRADES.get(low):
            return grade_current(state, low)
        card = _current_card(state)
        q = card["q"] if card else "?"
        return f"❓ {q}\n\nRéponds, puis note ta carte : « facile », « bien » ou « difficile »."

    if meta.get("onboarding_step", 0) < 3:
        return _onboard(state, t)

    if low.startswith("carte:") or "=>" in t:
        return _make_card(state, t)
    if low in ("révise", "réviser", "révision", "review", "cartes dues"):
        return start_review(state)
    if low in ("plan", "aujourd'hui", "aujourdhui", "programme", "du jour"):
        return plan_text(state)
    if low in ("stats", "progrès", "progres", "statistiques", "tableau de bord"):
        return stats_text(state)
    if low in ("idée", "idee", "défi", "defi", "créatif", "creatif", "inspiration"):
        return "✨ Défi créatif du jour : " + challenge_for(state)
    if low in ("aide", "help", "commandes", "?"):
        return HELP
    if low in ("résumé", "resume", "résume"):
        return summarize(state)
    if low == "profil":
        return profile_text(state)
    m = re.search(r"(\d+)\s*(?:min|minute|minutes)", low)
    if m and ("travaill" in low or "étudi" in low or "appris" in low or "pratiqu" in low):
        day_entry(state)["minutes"] += int(m.group(1))
        return (
            f"⏱️ {m.group(1)} min ajoutées aujourd'hui ({day_entry(state)['minutes']} min aujourd'hui, "
            f"{stats(state)['minutes']} min au total). Continue comme ça 🔥"
        )
    return _coach_reply(state, t)


def llm_reply(state, text):
    p = state["profile"]
    base = (p.get("provider_url") or "https://api.openai.com/v1").rstrip("/")
    sys = (
        "Tu es Compagnon, un coach d'apprentissage quotidien bienveillant et concis. Tu réponds en français. "
        f"Objectif de l'utilisateur : {p.get('goal')}. Niveau : {p.get('level')}. "
        f"Cartes à réviser aujourd'hui : {len(due_cards(state))}. "
        "Quand c'est pertinent, invite l'utilisateur à créer des flashcards au format : carte: question => réponse, "
        "et à réviser avec la commande « révise »."
    )
    history = [{"role": m["role"], "content": m["text"]} for m in state["messages"][-21:]]
    if history and history[-1]["role"] == "user" and history[-1]["content"] == text:
        history = history[:-1]
    body = json.dumps({
        "model": p.get("model") or "gpt-4o-mini",
        "messages": [{"role": "system", "content": sys}] + history + [{"role": "user", "content": text}],
        "temperature": 0.7,
    }).encode("utf-8")
    req = urllib.request.Request(base + "/chat/completions", data=body, headers={
        "Content-Type": "application/json",
        "Authorization": "Bearer " + (p.get("api_key") or ""),
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"]


def reply(state, text):
    if state["profile"].get("api_key"):
        try:
            return llm_reply(state, text)
        except Exception:
            return handle(state, text) + "\n\n(⚠️ le modèle distant n'a pas répondu, mode hors-ligne utilisé)"
    return handle(state, text)
