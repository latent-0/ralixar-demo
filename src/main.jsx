import React from 'react'
import ReactDOM from 'react-dom/client'
import './styles.css'

const routes = [
  { name: 'Balanced', mode: 'Road + Ocean', cost: 43000, hours: 52, reliability: 92 },
  { name: 'Lowest cost', mode: 'Rail + Ocean', cost: 35000, hours: 70, reliability: 80 },
]

function renderMarkdownBrief(markdown) {
  const escapeHtml = (value) => value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')

  const withEmphasis = escapeHtml(markdown)
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')

  const lines = withEmphasis.split('\n')
  const output = []
  let listType = null
  let listItems = []

  const flushList = () => {
    if (!listItems.length) return
    output.push(listType === 'ol' ? `<ol>${listItems.join('')}</ol>` : `<ul>${listItems.join('')}</ul>`)
    listType = null
    listItems = []
  }

  for (const rawLine of lines) {
    const line = rawLine.trim()

    if (!line) {
      flushList()
      continue
    }

    if (/^-\s+/.test(line)) {
      const item = line.replace(/^-\s+/, '')
      if (listType !== 'ul') {
        flushList()
        listType = 'ul'
      }
      listItems.push(`<li>${item}</li>`)
      continue
    }

    if (/^\d+\.\s+/.test(line)) {
      const item = line.replace(/^\d+\.\s+/, '')
      if (listType !== 'ol') {
        flushList()
        listType = 'ol'
      }
      listItems.push(`<li>${item}</li>`)
      continue
    }

    flushList()
    output.push(`<p>${line}</p>`)
  }

  flushList()
  return output.join('')
}

function App() {
  const [tab, setTab] = React.useState('E12')
  const [dwell, setDwell] = React.useState(60)
  const [events, setEvents] = React.useState(4)
  const [selected, setSelected] = React.useState(0)
  const [railClosed, setRailClosed] = React.useState(false)
  const [question, setQuestion] = React.useState('What should the operations team do next?')
  const [brief, setBrief] = React.useState('')
  const [loading, setLoading] = React.useState(false)
  const [error, setError] = React.useState('')

  const eta = React.useMemo(
    () =>
      new Date(Date.UTC(2026, 7, 23 + Math.max(0, 4 - events))).toLocaleDateString('en-GB', {
        day: '2-digit',
        month: 'short',
        year: 'numeric',
      }),
    [events],
  )

  const congestion = Math.round(dwell * 1.15)
  const activeRoute = railClosed ? routes[0] : routes[selected]

  const ask = async () => {
    setLoading(true)
    setError('')
    setBrief('')

    const context = tab === 'E12'
      ? `Shipment SHP-IN-2026-00841, ocean import from Singapore to Nhava Sheva. Last confirmed event: transshipment arrival. Independent arrival estimate: ${eta}. Observed events: ${events}. Predicted terminal dwell: ${congestion} hours. Carrier comparison is under review.`
      : `Route planning from Pune Plant to Mundra. Selected route: ${activeRoute.name}, ${activeRoute.mode}, INR ${activeRoute.cost}, ${activeRoute.hours} hours, reliability ${activeRoute.reliability}%. Rail closure recorded: ${railClosed ? 'yes' : 'no'}. Drayage vehicle capacity: 10. Two appointment slots currently free. Human approval is required before rerouting.`

    try {
      const response = await fetch('/api/operations', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ module: tab, context, question }),
      })

      const data = await response.json()
      if (!response.ok) throw new Error(data?.error || 'Operations Copilot is unavailable.')
      setBrief(data.answer)
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Operations Copilot is unavailable.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main>
      <header>
        <div><b>Ralixar</b><span> EXIM OPERATIONS</span></div>
        <nav>
          <button className={tab === 'E12' ? 'active' : ''} onClick={() => setTab('E12')}>Tracking · E12</button>
          <button className={tab === 'E10' ? 'active' : ''} onClick={() => setTab('E10')}>Planning · E10</button>
        </nav>
      </header>

      <section className="hero">
        <p className="eyebrow">{tab === 'E12' ? 'Predictive shipment tracking' : 'Intermodal route planning'}</p>
        <h1>{tab === 'E12' ? 'See what is moving, late, and needs attention.' : 'Choose routes with cost, time, and risk made clear.'}</h1>
        <p>Start with the current operational data, adjust a factor only when new information arrives, then ask for a decision brief in plain language.</p>
      </section>

      {tab === 'E12' ? (
        <section className="grid">
          <article className="card wide">
            <label>Shipment</label>
            <h2>SHP-IN-2026-00841</h2>
            <p>Singapore (SGSIN) → Nhava Sheva (INNSA) · Ocean import</p>
            <ol>
              <li><b>Confirmed</b> · Gated in at origin · 06 Aug</li>
              <li><b>Confirmed</b> · Arrived at transshipment hub · 14 Aug</li>
              <li><b>Predicted</b> · Destination arrival · {eta}</li>
            </ol>
          </article>

          <article className="card">
            <label>Independent arrival estimate</label>
            <h2>{eta}</h2>
            <p>Confidence: {Math.min(95, 64 + events * 6)}% · Based on {events} observed events</p>
            <input aria-label="Observed events" type="range" min="1" max="6" value={events} onChange={(e) => setEvents(Number(e.target.value))} />
          </article>

          <article className="card">
            <label>Port congestion forecast</label>
            <h2>{congestion} hours</h2>
            <p>{congestion > 96 ? 'High' : 'Moderate'} expected dwell at JNPT Nhava Sheva</p>
            <input aria-label="Recent median dwell" type="range" min="24" max="160" value={dwell} onChange={(e) => setDwell(Number(e.target.value))} />
          </article>
        </section>
      ) : (
        <section className="grid">
          <article className="card wide">
            <label>Available route choices</label>
            {routes.filter((_, index) => !railClosed || index === 0).map((route, index) => (
              <button key={route.name} className={`route ${route === activeRoute ? 'selected' : ''}`} onClick={() => setSelected(index)}>
                <b>{route.name}</b>
                <span>{route.mode}</span>
                <span>INR {route.cost.toLocaleString('en-IN')} · {route.hours}h · {route.reliability}% reliable</span>
              </button>
            ))}
          </article>

          <article className="card">
            <label>Network alert</label>
            <h2>{railClosed ? 'Rail closure recorded' : 'Network clear'}</h2>
            <p>{railClosed ? 'The rail option is excluded. The balanced route remains available for review.' : 'No active disruption is limiting the selected network.'}</p>
            <button onClick={() => setRailClosed(!railClosed)}>{railClosed ? 'Clear closure' : 'Record rail closure'}</button>
          </article>

          <article className="card">
            <label>Drayage readiness</label>
            <h2>2 slots free</h2>
            <p>TRK1 · Capacity 10 · Dronagiri ICD appointment window 09:00–12:00</p>
            <button onClick={() => alert('Appointment held for the selected operational plan.')}>Hold appointment</button>
          </article>
        </section>
      )}

      <section className="copilot">
        <div>
          <p className="eyebrow">Operations Copilot · {tab}</p>
          <h2>Ask anything about this {tab === 'E12' ? 'shipment' : 'plan'}.</h2>
          <p>The answer uses the state on this screen and recommends actions; it never books or reroutes autonomously.</p>
        </div>

        <textarea value={question} onChange={(e) => setQuestion(e.target.value)} />

        <div className="prompts">
          <button onClick={() => setQuestion('What should the operations team do next?')}>What should I do next?</button>
          <button onClick={() => setQuestion('What is the highest operational risk?')}>What is the biggest risk?</button>
          <button onClick={ask} disabled={loading}>{loading ? 'Preparing brief…' : 'Get operations brief'}</button>
        </div>

        {brief && <div className="markdown" dangerouslySetInnerHTML={{ __html: renderMarkdownBrief(brief) }} />}
        {error && <p className="error">{error}</p>}
      </section>
    </main>
  )
}

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
