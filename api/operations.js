// Vercel function for the Ralixar Operations Copilot.
// GROQ_API_KEY remains server-side; it is never sent to the browser.

const MODEL = process.env.GROQ_MODEL || 'llama-3.1-8b-instant';
const MAX_CONTEXT_CHARS = 8000;

const SYSTEM_PROMPT = `You are Ralixar Operations Copilot for international logistics.
You support E10 route planning and E12 predictive shipment tracking. Use only
the operational facts supplied. Do not claim to call carriers, execute bookings,
or have real-time access beyond those facts. Give a concise decision-ready
assessment with: priority, situation, recommended actions (max 4), risks, and
one question or data gap. Quantify only from supplied values. Never call this a
simulation or invent an event.`;

module.exports = async (req, res) => {
  res.setHeader('Cache-Control', 'no-store');
  res.setHeader('Content-Type', 'application/json; charset=utf-8');

  if (req.method === 'OPTIONS') {
    res.setHeader('Allow', 'POST, OPTIONS');
    return res.status(204).end();
  }
  if (req.method !== 'POST') return res.status(405).json({ error: 'Method not allowed.' });
  if (!process.env.GROQ_API_KEY) {
    return res.status(503).json({ error: 'Operations copilot is not configured. Set GROQ_API_KEY on the server.' });
  }

  const body = typeof req.body === 'object' && req.body ? req.body : {};
  const module = String(body.module || 'operations').toUpperCase();
  const context = String(body.context || '').trim().slice(0, MAX_CONTEXT_CHARS);
  const question = String(body.question || 'What should the operations team do next?').trim().slice(0, 1000);
  if (!context) return res.status(400).json({ error: 'Operational context is required.' });

  try {
    const providerResponse = await fetch('https://api.groq.com/openai/v1/chat/completions', {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${process.env.GROQ_API_KEY}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        model: MODEL,
        temperature: 0.2,
        max_tokens: 550,
        messages: [
          { role: 'system', content: SYSTEM_PROMPT },
          { role: 'user', content: `Module: ${module}\nOperational context:\n${context}\n\nQuestion: ${question}` },
        ],
      }),
    });

    if (!providerResponse.ok) {
      return res.status(502).json({ error: `AI provider returned HTTP ${providerResponse.status}. Check the server key and try again.` });
    }
    const result = await providerResponse.json();
    const answer = result?.choices?.[0]?.message?.content?.trim();
    if (!answer) return res.status(502).json({ error: 'AI provider returned an empty response. Please try again.' });
    return res.status(200).json({ answer, model: MODEL, usage: { total_tokens: result?.usage?.total_tokens ?? null } });
  } catch (_error) {
    return res.status(502).json({ error: 'Operations copilot is temporarily unavailable. Please try again shortly.' });
  }
};
