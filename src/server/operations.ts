import { createServerFn } from '@tanstack/react-start'

type BriefInput = { module: 'E10' | 'E12'; context: string; question: string }

export const getOperationsBrief = createServerFn({ method: 'POST' })
  .validator((data: BriefInput) => {
    if (!data || !['E10', 'E12'].includes(data.module) || !data.context?.trim()) throw new Error('A module and operational context are required.')
    return { module: data.module, context: data.context.slice(0, 8000), question: (data.question || 'What should the operations team do next?').slice(0, 1000) }
  })
  .handler(async ({ data }) => {
    const key = process.env.GROQ_API_KEY
    if (!key) throw new Error('Operations Copilot is not configured. Set GROQ_API_KEY on the server.')
    const response = await fetch('https://api.groq.com/openai/v1/chat/completions', {
      method: 'POST',
      headers: { Authorization: `Bearer ${key}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({
        model: process.env.GROQ_MODEL || 'meta-llama/llama-prompt-guard-2-22m', temperature: 0.2, max_tokens: 550,
        messages: [
          { role: 'system', content: 'You are Ralixar Operations Copilot for E10 route planning and E12 predictive tracking. Use only supplied facts. Give a concise decision-ready assessment with priority, situation, recommended actions (max 4), risks, and one data gap. Never claim real-time access, execute actions, call this a simulation, or invent events.' },
          { role: 'user', content: `Module: ${data.module}\nOperational context:\n${data.context}\n\nQuestion: ${data.question}` },
        ],
      }),
    })
    if (!response.ok) throw new Error(`AI provider returned HTTP ${response.status}. Check the configured Groq key.`)
    const result = await response.json() as { choices?: Array<{ message?: { content?: string } }>; usage?: { total_tokens?: number } }
    const answer = result.choices?.[0]?.message?.content?.trim()
    if (!answer) throw new Error('AI provider returned an empty response.')
    return { answer, model: process.env.GROQ_MODEL || 'meta-llama/llama-prompt-guard-2-22m', tokens: result.usage?.total_tokens ?? null }
  })
