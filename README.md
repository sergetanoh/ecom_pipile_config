# Bibliothèque API

Backend Express simple pour la gestion d'une bibliothèque (livres + emprunts). Stockage en mémoire — idéal pour brancher ta propre pipeline CI/CD.

## Démarrage

```bash
npm install
npm start
```

Mode watch :

```bash
npm run dev
```

Tests :

```bash
npm test
```

API disponible sur `http://localhost:3000` (ou `PORT` si défini).

## Endpoints

| Méthode | Route | Description |
|---------|-------|-------------|
| GET | `/health` | Santé du service |
| GET | `/api/books` | Liste des livres |
| GET | `/api/books/:id` | Détail d'un livre |
| POST | `/api/books` | Créer un livre |
| PUT | `/api/books/:id` | Modifier un livre |
| DELETE | `/api/books/:id` | Supprimer un livre |
| GET | `/api/loans` | Liste des emprunts (`?active=true`) |
| GET | `/api/loans/:id` | Détail d'un emprunt |
| POST | `/api/loans` | Emprunter un livre |
| POST | `/api/loans/:id/return` | Rendre un livre |

### Exemples

```bash
# Créer un livre
curl -X POST http://localhost:3000/api/books \
  -H "Content-Type: application/json" \
  -d "{\"title\":\"Dune\",\"author\":\"Frank Herbert\",\"year\":1965}"

# Emprunter
curl -X POST http://localhost:3000/api/loans \
  -H "Content-Type: application/json" \
  -d "{\"bookId\":\"1\",\"borrowerName\":\"Jean Martin\"}"

# Rendre
curl -X POST http://localhost:3000/api/loans/1/return
```

## Structure

```
src/
  app.js          # Configuration Express (exportée pour les tests)
  server.js       # Point d'entrée (écoute HTTP)
  data/store.js   # Stockage en mémoire
  routes/
    books.js
    loans.js
tests/
  books.test.js
```

## Pipeline

Aucune config CI n'est fournie : à toi de brancher Express (lint, tests, build/deploy) dans ta pipeline.
