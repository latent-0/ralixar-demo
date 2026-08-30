const MODEL = process.env.GROQ_MODEL || 'llama-3.1-8b-instant';
const MAX_CONTEXT_CHARS = 8000;

const SYSTEM_PROMPT = `You are Ralixar Operations Copilot for international logistics.
You support E10 route planning and E12 predictive shipment tracking. Use only
the operational facts supplied. Do not claim to call carriers, execute bookings,
or have real-time access beyond those facts. Give a concise decision-ready
assessment with: priority, situation, recommended actions (max 4), risks, and
one question or data gap. Quantify only from supplied values. Never call this a
simulation or invent an event.`;

async function generateOperationsBrief(body = {}) {
  if (!process.env.GROQ_API_KEY) return { status: 503, payload: { error: 'Operations copilot is not configured. Set GROQ_API_KEY on the server.' } };
  const module = String(body.module || 'operations').toUpperCase();
  const context = String(body.context || '').trim().slice(0, MAX_CONTEXT_CHARS);
  const question = String(body.question || 'What should the operations team do next?').trim().slice(0, 1000);
  if (!context) return { status: 400, payload: { error: 'Operational context is required.' } };
  try {
    const response = await fetch('https://api.groq.com/openai/v1/chat/completions', {
      method: 'POST', headers: { Authorization: `Bearer ${process.env.GROQ_API_KEY}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ model: MODEL, temperature: 0.2, max_tokens: 550, messages: [
        { role: 'system', content: SYSTEM_PROMPT },
        { role: 'user', content: `Module: ${module}\nOperational context:\n${context}\n\nQuestion: ${question}` },
      ] }),
    });
    if (!response.ok) return { status: 502, payload: { error: `AI provider returned HTTP ${response.status}. Check the server key and try again.` } };
    const result = await response.json();
    const answer = result?.choices?.[0]?.message?.content?.trim();
    if (!answer) return { status: 502, payload: { error: 'AI provider returned an empty response. Please try again.' } };
    return { status: 200, payload: { answer, model: MODEL, usage: { total_tokens: result?.usage?.total_tokens ?? null } } };
  } catch (_error) {
    return { status: 502, payload: { error: 'Operations copilot is temporarily unavailable. Please try again shortly.' } };
  }
}

module.exports = { generateOperationsBrief };
