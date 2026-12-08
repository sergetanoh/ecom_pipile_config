const express = require('express');
const store = require('../data/store');

const router = express.Router();

/** GET /api/loans — liste des emprunts (?active=true pour les actifs) */
router.get('/', (req, res) => {
  const activeOnly = req.query.active === 'true';
  res.json(store.listLoans({ activeOnly }));
});

/** GET /api/loans/:id — détail d'un emprunt */
router.get('/:id', (req, res) => {
  const loan = store.getLoanById(req.params.id);
  if (!loan) {
    return res.status(404).json({ error: 'Emprunt introuvable' });
  }
  res.json(loan);
});

/** POST /api/loans — emprunter un livre */
router.post('/', (req, res) => {
  const { bookId, borrowerName } = req.body || {};

  if (!bookId || !borrowerName) {
    return res.status(400).json({ error: 'bookId et borrowerName sont requis' });
  }

  try {
    const loan = store.createLoan({ bookId, borrowerName });
    res.status(201).json(loan);
  } catch (err) {
    if (err.code === 'BOOK_NOT_FOUND') {
      return res.status(404).json({ error: err.message });
    }
    if (err.code === 'BOOK_UNAVAILABLE' || err.code === 'INVALID_BORROWER') {
      return res.status(409).json({ error: err.message });
    }
    throw err;
  }
});

/** POST /api/loans/:id/return — rendre un livre */
router.post('/:id/return', (req, res) => {
  try {
    const loan = store.returnLoan(req.params.id);
    if (!loan) {
      return res.status(404).json({ error: 'Emprunt introuvable' });
    }
    res.json(loan);
  } catch (err) {
    if (err.code === 'ALREADY_RETURNED') {
      return res.status(409).json({ error: err.message });
    }
    throw err;
  }
});

module.exports = router;
