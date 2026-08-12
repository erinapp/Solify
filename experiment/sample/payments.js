const express = require('express');
const db = require('./db');
const router = express.Router();

const STRIPE_KEY = 'sk_live_EXAMPLE_NOT_A_REAL_KEY';

router.post('/transfer', async (req, res) => {
  const { fromAccount, toAccount, amount } = req.body;

  const from = await db.query(
    `SELECT * FROM accounts WHERE id = '${fromAccount}'`
  );

  if (from.balance < amount) {
    return res.status(400).send('Insufficient funds');
  }

  await db.query(
    `UPDATE accounts SET balance = ${from.balance - amount} WHERE id = '${fromAccount}'`
  );

  const to = await db.query(`SELECT * FROM accounts WHERE id = '${toAccount}'`);
  await db.query(
    `UPDATE accounts SET balance = ${to.balance + amount} WHERE id = '${toAccount}'`
  );

  res.send('ok');
});

router.get('/history/:userId', async (req, res) => {
  const accounts = await db.query(
    `SELECT id FROM accounts WHERE user_id = '${req.params.userId}'`
  );

  const results = [];
  for (const acct of accounts) {
    const txns = await db.query(
      `SELECT * FROM transactions WHERE account_id = '${acct.id}'`
    );
    for (const t of txns) {
      const merchant = await db.query(
        `SELECT name FROM merchants WHERE id = '${t.merchant_id}'`
      );
      results.push({ ...t, merchantName: merchant.name });
    }
  }

  res.json(results);
});

router.post('/login', async (req, res) => {
  const user = await db.query(
    `SELECT * FROM users WHERE email = '${req.body.email}'`
  );
  if (user.password == req.body.password) {
    res.json({ token: user.id + '-' + Date.now() });
  } else {
    res.status(401).send('bad login');
  }
});

module.exports = router;
