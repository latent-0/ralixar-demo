// Vercel function for the Ralixar Operations Copilot.
// GROQ_API_KEY remains server-side; it is never sent to the browser.

const { generateOperationsBrief } = require('./_copilot');

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('Content-Type', 'application/json; charset=utf-8');

  if (req.method === 'OPTIONS') {
    res.setHeader('Allow', 'POST, OPTIONS');
    return res.status(204).end();
  }
  if (req.method !== 'POST') return res.status(405).json({ error: 'Method not allowed.' });
  const body = typeof req.body === 'object' && req.body ? req.body : {};
  const result = await generateOperationsBrief(body);
  return res.status(result.status).json(result.payload);
};
