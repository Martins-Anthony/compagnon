# 🌱 Compagnon

Ton tuteur d'apprentissage et de créativité, personnel et quotidien. Une petite
application web qui tourne **100 % sur ta machine** : tes données restent chez
toi, et le « cerveau » du chat peut être un vrai modèle IA via ta clé API
(Mistral par défaut) — la clé reste stockée localement, jamais affichée ni exportée.

## Lancer (un seul geste)

```bash
./compagnon.sh          # lance le serveur ET ouvre ton navigateur automatiquement
# ou : python3 app.py   → http://127.0.0.1:8000 s'ouvre tout seul
python3 app.py 9000     # port au choix
```

Aucune dépendance à installer : uniquement la bibliothèque standard de Python 3.
Astuce : crée un raccourci bureau vers `compagnon.sh` pour lancer l'app en un clic.

## Ce que ça fait chaque jour

- **Leçon du jour** (`leçon`) : générée pour ton objectif — 3 points clés avec
  exemples, 1 exercice de 10 min, et 3 flashcards créées automatiquement.
- **Explications à la demande** : `explique <sujet>` — n'importe quel sujet, dans le
  contexte de ton objectif.
- **Chat avec un tuteur** qui te connaît (objectif, niveau, leçons vues, cartes dues).
- **Flashcards à répétition espacée** (Leitner, 5 boîtes) : `carte: question => réponse`,
  puis `révise` — avec une clé API, **tes réponses sont corrigées automatiquement** ;
  sinon note-toi facile / bien / difficile.
- **Plan du jour** : leçon + révision + défi créatif, calibré sur tes minutes/jour.
- **Série (streak) 🔥, minutes, leçons, statistiques** dans le panneau de gauche.
- **Défi créatif du jour** (« idée »).
- **Export de toutes tes données** en un clic (bouton 💾).
- **Changement d'objectif** → une nouvelle première leçon est générée immédiatement.

## Commandes du chat

| Commande | Effet |
|---|---|
| `leçon` | leçon du jour, générée pour ton objectif |
| `explique <sujet>` | explication détaillée d'un sujet |
| `leçons` | liste de tes leçons |
| `plan` | programme du jour |
| `révise` | révision des cartes dues |
| `carte: question => réponse` | crée une flashcard |
| `idée` | défi créatif du jour |
| `j'ai travaillé 30 min` | compte tes minutes |
| `stats` | tes progrès |
| `résumé` | résumé de la session |
| `aide` | liste des commandes |
| `reset` | tout recommencer |

## Activer le vrai cerveau IA (recommandé)

1. Crée une clé API gratuite sur [console.mistral.ai](https://console.mistral.ai) (crédit offert à l'inscription).
2. Dans l'app : ⚙️ Profil & réglages → colle la clé (fournisseur `https://api.mistral.ai/v1` et modèle `mistral-small-latest` sont pré-remplis).
3. C'est tout : leçons personnalisées, explications, correction des réponses.

Sans clé, l'app fonctionne en mode hors-ligne (plan, cartes, suivi) mais ne peut
ni générer de leçons détaillées ni corriger tes réponses. Tape `CLEAR` dans le champ
clé pour la supprimer.

### Dépannage : « modèle distant indisponible »

- Clique sur **🔌 Tester la connexion au modèle** dans ⚙️ : il affiche la vraie
  raison (ex : `HTTP 401` = clé invalide ou incomplète, `HTTP 404` = mauvaise URL
  de fournisseur, `connexion impossible` = réseau).
- Vérifie que l'URL est bien `https://api.mistral.ai/v1` et le modèle
  `mistral-small-latest` (les anciennes données v1 sont migrées automatiquement).
- La clé doit être copiée **en entier** depuis console.mistral.ai (affichée une seule fois).

## Données et vie privée

- Tout est stocké dans `data/store.json`, sur ta machine uniquement (permissions 0600).
- Le serveur écoute uniquement sur `127.0.0.1` (boucle locale).
- La clé API n'est jamais renvoyée par l'API ni incluse dans l'export.
- Bouton 💾 pour exporter (télécharger) toutes tes données en JSON.

## Structure

```
compagnon/
├── compagnon.sh      # lanceur en un clic (ouvre le navigateur)
├── app.py            # serveur web local (bibliothèque standard uniquement)
├── coach.py          # moteur du coach : hors-ligne + tuteur IA via clé API
├── store.py          # persistance JSON locale
├── static/           # interface web (HTML/CSS/JS vanilla)
└── data/             # tes données (créé au premier lancement, ignoré par git)
```
