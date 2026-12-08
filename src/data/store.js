const { v4: uuidv4 } = require('uuid');

/** Stockage en mémoire — simple et suffisant pour démarrer / tester la pipeline */
const books = [
  {
    id: '1',
    title: 'Le Petit Prince',
    author: 'Antoine de Saint-Exupéry',
    isbn: '978-2070612758',
    year: 1943,
    available: true,
  },
  {
    id: '2',
    title: '1984',
    author: 'George Orwell',
    isbn: '978-2070368228',
    year: 1949,
    available: true,
  },
  {
    id: '3',
    title: 'L\'Étranger',
    author: 'Albert Camus',
    isbn: '978-2070360024',
    year: 1942,
    available: false,
  },
];

const loans = [
  {
    id: '1',
    bookId: '3',
    borrowerName: 'Marie Dupont',
    borrowedAt: '2026-03-01T10:00:00.000Z',
    returnedAt: null,
  },
];

function listBooks() {
  return books;
}

function getBookById(id) {
  return books.find((b) => b.id === id) || null;
}

function createBook({ title, author, isbn, year }) {
  const book = {
    id: uuidv4(),
    title,
    author,
    isbn: isbn || null,
    year: year ?? null,
    available: true,
  };
  books.push(book);
  return book;
}

function updateBook(id, updates) {
  const book = getBookById(id);
  if (!book) return null;

  if (updates.title !== undefined) book.title = updates.title;
  if (updates.author !== undefined) book.author = updates.author;
  if (updates.isbn !== undefined) book.isbn = updates.isbn;
  if (updates.year !== undefined) book.year = updates.year;
  if (updates.available !== undefined) book.available = updates.available;

  return book;
}

function deleteBook(id) {
  const index = books.findIndex((b) => b.id === id);
  if (index === -1) return false;

  const hasActiveLoan = loans.some((l) => l.bookId === id && !l.returnedAt);
  if (hasActiveLoan) {
    const err = new Error('Impossible de supprimer un livre actuellement emprunté');
    err.code = 'BOOK_ON_LOAN';
    throw err;
  }

  books.splice(index, 1);
  return true;
}

function listLoans({ activeOnly = false } = {}) {
  if (activeOnly) return loans.filter((l) => !l.returnedAt);
  return loans;
}

function getLoanById(id) {
  return loans.find((l) => l.id === id) || null;
}

function createLoan({ bookId, borrowerName }) {
  const book = getBookById(bookId);
  if (!book) {
    const err = new Error('Livre introuvable');
    err.code = 'BOOK_NOT_FOUND';
    throw err;
  }
  if (!book.available) {
    const err = new Error('Livre déjà emprunté');
    err.code = 'BOOK_UNAVAILABLE';
    throw err;
  }
  if (!borrowerName || !String(borrowerName).trim()) {
    const err = new Error('Nom de l\'emprunteur requis');
    err.code = 'INVALID_BORROWER';
    throw err;
  }

  const loan = {
    id: uuidv4(),
    bookId,
    borrowerName: String(borrowerName).trim(),
    borrowedAt: new Date().toISOString(),
    returnedAt: null,
  };

  book.available = false;
  loans.push(loan);
  return loan;
}

function returnLoan(id) {
  const loan = getLoanById(id);
  if (!loan) return null;
  if (loan.returnedAt) {
    const err = new Error('Emprunt déjà rendu');
    err.code = 'ALREADY_RETURNED';
    throw err;
  }

  loan.returnedAt = new Date().toISOString();
  const book = getBookById(loan.bookId);
  if (book) book.available = true;

  return loan;
}

module.exports = {
  listBooks,
  getBookById,
  createBook,
  updateBook,
  deleteBook,
  listLoans,
  getLoanById,
  createLoan,
  returnLoan,
};
