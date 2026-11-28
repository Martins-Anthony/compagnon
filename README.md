# 🌱 Compagnon

Ton coach d'apprentissage et de créativité, personnel et quotidien. Une petite
application web qui tourne **100 % sur ta machine** : aucun compte, aucune
donnée envoyée ailleurs (sauf si tu configures toi-même une clé API).

## Lancer

```bash
python3 app.py          # puis ouvre http://127.0.0.1:8000
python3 app.py 9000     # port au choix
```

Aucune dépendance à installer : uniquement la bibliothèque standard de Python 3.

## Ce que ça fait chaque jour

- **Chat avec un coach** qui te pose des questions (méthode socratique), te
  challenge et te pousse à retenir l'essentiel.
- **Plan du jour** généré automatiquement : révision + nouveau concept + défi
  créatif, calibré sur le nombre de minutes que tu t'es fixé.
- **Flashcards à répétition espacée** (système de Leitner, 5 boîtes) : crée une
  carte avec `carte: question => réponse`, puis lance `révise` et note-toi
  facile / bien / difficile. Les cartes reviennent au bon moment.
- **Série (streak) 🔥, minutes d'apprentissage, statistiques** dans le panneau
  de gauche pour voir tes progrès.
- **Défi créatif du jour** (« idée ») pour nourrir ta créativité.
- **Export de toutes tes données** en un clic (bouton 💾).

## Commandes du chat

| Commande | Effet |
|---|---|
| `plan` | programme du jour |
| `révise` | révision des cartes dues |
| `carte: question => réponse` | crée une flashcard |
| `idée` | défi créatif du jour |
| `j'ai travaillé 30 min` | compte tes minutes |
| `stats` | tes progrès |
| `résumé` | résumé de la session |
| `aide` | liste des commandes |
| `reset` | tout recommencer |

## Moteur du chat (optionnel)

Par défaut, le chat fonctionne **hors-ligne** (aucune clé, aucun réseau).
Dans ⚙️ Profil & réglages, tu peux optionnellement entrer une clé API et une
URL de fournisseur compatible OpenAI pour brancher le chat sur un vrai modèle
de langage. La clé est stockée uniquement dans `data/store.json` (permissions
0600), n'est jamais affichée ni exportée. Tape `CLEAR` dans le champ pour la
supprimer.

## Données et vie privée

- Tout est stocké dans `data/store.json`, sur ta machine uniquement.
- Le serveur écoute uniquement sur `127.0.0.1` (boucle locale).
- Bouton 💾 pour exporter (télécharger) toutes tes données en JSON.

## Structure

```
compagnon/
├── app.py            # serveur web local (bibliothèque standard uniquement)
├── coach.py          # moteur du coach hors-ligne + connecteur API optionnel
├── store.py          # persistance JSON locale
├── static/           # interface web (HTML/CSS/JS vanilla)
└── data/             # tes données (créé au premier lancement)
```
