const express = require('express');
const cors = require('cors');
const booksRouter = require('./routes/books');
const loansRouter = require('./routes/loans');

const app = express();

app.use(cors());
app.use(express.json());

app.get('/health', (_req, res) => {
  res.json({ status: 'ok', service: 'bibliotheque-api' });
});

app.get('/', (_req, res) => {
  res.json({
    message: 'API Gestion de Bibliothèque',
    endpoints: {
      health: 'GET /health',
      books: 'GET|POST /api/books',
      book: 'GET|PUT|DELETE /api/books/:id',
      loans: 'GET|POST /api/loans',
      loan: 'GET /api/loans/:id',
      return: 'POST /api/loans/:id/return',
    },
  });
});

app.use('/api/books', booksRouter);
app.use('/api/loans', loansRouter);

app.use((err, _req, res, _next) => {
  console.error(err);
  res.status(500).json({ error: 'Erreur serveur interne' });
});

module.exports = app;
