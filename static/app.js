const $ = (s) => document.querySelector(s);
let state = null;

async function api(path, body) {
  const opt = body
    ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }
    : {};
  const r = await fetch(path, opt);
  return r.json();
}

function esc(s) {
  return s.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function render() {
  if (!state) return;
  $("#streak").textContent = "🔥 " + state.stats.streak;
  $("#plan").textContent = state.plan || "Définis ton objectif dans ⚙️ Profil & réglages pour recevoir un plan chaque jour.";
  $("#stats").innerHTML =
    `<div>📅 Jours actifs : <b>${state.stats.active_days}</b></div>` +
    `<div>🃏 Cartes : <b>${state.stats.cards}</b> (${state.stats.due} dues aujourd'hui)</div>` +
    `<div>⏱️ ${state.stats.minutes} min d'apprentissage au total</div>` +
    `<div>💬 ${state.stats.messages} messages échangés</div>`;
  const ls = state.lessons || [];
  $("#lessons").innerHTML = ls.length
    ? `<div style="margin-top:8px;color:var(--muted);font-size:12.5px">📖 Dernière leçon : <b>${esc(ls[ls.length - 1].title)}</b></div>`
    : "";
  $("#due").textContent = state.stats.due;
  const box = $("#messages");
  box.innerHTML = state.messages
    .map((m) => `<div class="msg ${m.role}"><div class="bubble">${esc(m.text).replace(/\n/g, "<br>")}</div></div>`)
    .join("");
  box.scrollTop = box.scrollHeight;
  $("#grades").classList.toggle("hidden", state.awaiting !== "review");
}

async function refresh() {
  state = await api("/api/state");
  render();
}

async function send(text) {
  if (!text || !text.trim()) return;
  const r = await api("/api/message", { text });
  if (r.state) state = r.state;
  render();
}

$("#f").addEventListener("submit", (e) => {
  e.preventDefault();
  const inp = $("#in");
  const v = inp.value;
  inp.value = "";
  send(v);
});

document.querySelectorAll("[data-cmd]").forEach((b) =>
  b.addEventListener("click", () => send(b.dataset.cmd))
);

document.querySelectorAll("[data-grade]").forEach((b) =>
  b.addEventListener("click", async () => {
    const r = await api("/api/grade", { grade: b.dataset.grade });
    if (r.state) {
      state = r.state;
      render();
    }
  })
);

function openDialog(formId) {
  $("#cardForm").classList.add("hidden");
  $("#profileForm").classList.add("hidden");
  $(formId).classList.remove("hidden");
  $("#dlg").showModal();
}

$("#btnCard").addEventListener("click", () => openDialog("#cardForm"));

$("#btnProfile").addEventListener("click", () => {
  const p = state.profile;
  $("#goal").value = p.goal || "";
  $("#level").value = p.level || "";
  $("#minutes").value = p.minutes || 15;
  $("#model").value = p.model || "";
  $("#provider").value = p.provider_url || "";
  $("#apikey").value = "";
  $("#apikey").placeholder = p.api_key_set
    ? "Clé enregistrée — laisser vide pour garder, taper CLEAR pour supprimer"
    : "Clé API optionnelle (sinon le chat reste 100 % local)";
  openDialog("#profileForm");
});

$("#profileForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const r = await api("/api/profile", {
    goal: $("#goal").value,
    level: $("#level").value,
    minutes: $("#minutes").value,
    model: $("#model").value,
    provider_url: $("#provider").value,
    api_key: $("#apikey").value,
  });
  if (r.state) state = r.state;
  $("#dlg").close();
  render();
});

$("#cardForm").addEventListener("submit", async (e) => {
  e.preventDefault();
  const r = await api("/api/card", { q: $("#cq").value, a: $("#ca").value });
  if (r.state) state = r.state;
  $("#cq").value = "";
  $("#ca").value = "";
  $("#dlg").close();
  render();
});

$("#btnTestKey").addEventListener("click", async () => {
  $("#keyTest").textContent = "test en cours…";
  await api("/api/profile", {
    goal: $("#goal").value,
    level: $("#level").value,
    minutes: $("#minutes").value,
    model: $("#model").value,
    provider_url: $("#provider").value,
    api_key: $("#apikey").value,
  });
  const r = await api("/api/test-key");
  $("#keyTest").textContent = r.ok
    ? "✅ connexion OK"
    : "❌ " + (r.detail || r.error || "réponse inattendue du serveur — redémarre l'app (Ctrl+C puis python app.py)");
});

$("#dlgClose").addEventListener("click", () => $("#dlg").close());
$("#dlgClose2").addEventListener("click", () => $("#dlg").close());

refresh();
