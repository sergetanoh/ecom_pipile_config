const express = require('express');
const store = require('../data/store');

const router = express.Router();

/** GET /api/books — liste tous les livres */
router.get('/', (_req, res) => {
  res.json(store.listBooks());
});

/** GET /api/books/:id — détail d'un livre */
router.get('/:id', (req, res) => {
  const book = store.getBookById(req.params.id);
  if (!book) {
    return res.status(404).json({ error: 'Livre introuvable' });
  }
  res.json(book);
});

/** POST /api/books — créer un livre */
router.post('/', (req, res) => {
  const { title, author, isbn, year } = req.body || {};

  if (!title || !author) {
    return res.status(400).json({ error: 'title et author sont requis' });
  }

  const book = store.createBook({ title, author, isbn, year });
  res.status(201).json(book);
});

/** PUT /api/books/:id — mettre à jour un livre */
router.put('/:id', (req, res) => {
  const book = store.updateBook(req.params.id, req.body || {});
  if (!book) {
    return res.status(404).json({ error: 'Livre introuvable' });
  }
  res.json(book);
});

/** DELETE /api/books/:id — supprimer un livre */
router.delete('/:id', (req, res) => {
  try {
    const deleted = store.deleteBook(req.params.id);
    if (!deleted) {
      return res.status(404).json({ error: 'Livre introuvable' });
    }
    res.status(204).send();
  } catch (err) {
    if (err.code === 'BOOK_ON_LOAN') {
      return res.status(409).json({ error: err.message });
    }
    throw err;
  }
});

module.exports = router;
