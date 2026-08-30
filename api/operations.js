export default async function handler(req, res) {
  if (req.method === 'OPTIONS') {
    res.setHeader('Access-Control-Allow-Origin', '*');
    res.setHeader('Access-Control-Allow-Methods', 'POST, OPTIONS');
    res.setHeader('Access-Control-Allow-Headers', 'Content-Type');
    res.status(204).end();
    return;
  }

  if (req.method !== 'POST') {
    res.status(405).json({ error: 'Method not allowed.' });
    return;
  }

  const body = typeof req.body === 'object' && req.body ? req.body : {};
  const key = process.env.GROQ_API_KEY;

  if (!key) {
    res.status(503).json({ error: 'Operations Copilot is not configured. Set GROQ_API_KEY on the server.' });
    return;
  }

  try {
    const response = await fetch('https://api.groq.com/openai/v1/chat/completions', {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${key}`,
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        model: process.env.GROQ_MODEL || 'meta-llama/llama-prompt-guard-2-22m',
        temperature: 0.2,
        max_tokens: 550,
        messages: [
          {
            role: 'system',
            content: 'You are Ralixar Operations Copilot for E10 route planning and E12 predictive tracking. Use only supplied facts. Give a concise decision-ready assessment with priority, situation, recommended actions (max 4), risks, and one data gap. Never claim real-time access, execute actions, call this a simulation, or invent events.',
          },
          {
            role: 'user',
            content: `Module: ${String(body.module || 'E12').toUpperCase()}\nOperational context:\n${String(body.context || '').slice(0, 8000)}\n\nQuestion: ${String(body.question || 'What should the operations team do next?').slice(0, 1000)}`,
          },
        ],
      }),
    });

    if (!response.ok) {
      res.status(502).json({ error: `AI provider returned HTTP ${response.status}. Check the configured Groq key.` });
      return;
    }

    const result = await response.json();
    const answer = result?.choices?.[0]?.message?.content?.trim();

    if (!answer) {
      res.status(502).json({ error: 'AI provider returned an empty response.' });
      return;
    }

    res.status(200).json({
      answer,
      model: process.env.GROQ_MODEL || 'meta-llama/llama-prompt-guard-2-22m',
      tokens: result?.usage?.total_tokens ?? null,
    });
  } catch (_error) {
    res.status(502).json({ error: 'Operations copilot is temporarily unavailable. Please try again shortly.' });
  }
}
