const { describe, it } = require('node:test');
const assert = require('node:assert/strict');
const app = require('../src/app');

function request(method, path, body) {
  return new Promise((resolve, reject) => {
    const server = app.listen(0, async () => {
      const { port } = server.address();
      try {
        const res = await fetch(`http://127.0.0.1:${port}${path}`, {
          method,
          headers: body ? { 'Content-Type': 'application/json' } : undefined,
          body: body ? JSON.stringify(body) : undefined,
        });
        const text = await res.text();
        const data = text ? JSON.parse(text) : null;
        resolve({ status: res.status, data });
      } catch (err) {
        reject(err);
      } finally {
        server.close();
      }
    });
  });
}

describe('API bibliothèque', () => {
  it('GET /health renvoie ok', async () => {
    const { status, data } = await request('GET', '/health');
    assert.equal(status, 200);
    assert.equal(data.status, 'ok');
  });

  it('GET /api/books renvoie une liste', async () => {
    const { status, data } = await request('GET', '/api/books');
    assert.equal(status, 200);
    assert.ok(Array.isArray(data));
    assert.ok(data.length >= 1);
  });

  it('POST /api/books crée un livre', async () => {
    const { status, data } = await request('POST', '/api/books', {
      title: 'Test Book',
      author: 'Auteur Test',
      year: 2024,
    });
    assert.equal(status, 201);
    assert.equal(data.title, 'Test Book');
    assert.equal(data.available, true);
  });
});
