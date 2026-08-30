import React from 'react'
import ReactDOM from 'react-dom/client'
import * as XLSX from 'xlsx'
import './styles.css'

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

function DonutChart({ segments }) {
  const total = segments.reduce((sum, item) => sum + item.value, 0) || 1
  let offset = 0

  return (
    <svg viewBox="0 0 120 120" className="donut-chart" role="img" aria-label="Operations distribution">
      <circle cx="60" cy="60" r="38" fill="none" stroke="#e7ecf4" strokeWidth="16" />
      {segments.map((segment) => {
        const angle = (segment.value / total) * 100
        const dash = (segment.value / total) * 238
        const circle = (
          <circle
            key={segment.label}
            cx="60"
            cy="60"
            r="38"
            fill="none"
            stroke={segment.color}
            strokeWidth="16"
            strokeDasharray={`${dash} 238`}
            strokeDashoffset={-offset}
            strokeLinecap="round"
            transform="rotate(-90 60 60)"
          />
        )
        offset += dash
        return circle
      })}
      <text x="60" y="58" textAnchor="middle" className="chart-total">{total}</text>
      <text x="60" y="74" textAnchor="middle" className="chart-label">active</text>
    </svg>
  )
}

function SpiderChart({ values, labels }) {
  const size = 180
  const center = size / 2
  const radius = 62
  const maxValue = 100

  const points = values.map((value, index) => {
    const angle = (Math.PI * 2 * index) / values.length - Math.PI / 2
    const x = center + Math.cos(angle) * radius * (value / maxValue)
    const y = center + Math.sin(angle) * radius * (value / maxValue)
    return `${x},${y}`
  }).join(' ')

  const axes = values.map((_, index) => {
    const angle = (Math.PI * 2 * index) / values.length - Math.PI / 2
    const x = center + Math.cos(angle) * radius
    const y = center + Math.sin(angle) * radius
    const labelX = center + Math.cos(angle) * (radius + 20)
    const labelY = center + Math.sin(angle) * (radius + 20)
    return { x, y, labelX, labelY, label: labels[index] }
  })

  return (
    <svg viewBox="0 0 180 180" className="spider-chart" role="img" aria-label="Performance spider chart">
      {[20, 40, 60, 80, 100].map((ring) => {
        const ringPoints = Array.from({ length: values.length }, (_, index) => {
          const angle = (Math.PI * 2 * index) / values.length - Math.PI / 2
          const x = center + Math.cos(angle) * radius * (ring / maxValue)
          const y = center + Math.sin(angle) * radius * (ring / maxValue)
          return `${x},${y}`
        }).join(' ')
        return <polygon key={ring} points={ringPoints} className="spider-ring" />
      })}

      {axes.map((axis) => (
        <g key={axis.label}>
          <line x1={center} y1={center} x2={axis.x} y2={axis.y} className="spider-axis" />
          <text x={axis.labelX} y={axis.labelY} className="spider-label" textAnchor="middle" dominantBaseline="middle">{axis.label}</text>
        </g>
      ))}
      <polygon points={points} className="spider-shape" />
    </svg>
  )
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
  const [uploadedFileName, setUploadedFileName] = React.useState('')
  const [uploadedData, setUploadedData] = React.useState([])
  const [ingestSummary, setIngestSummary] = React.useState('')
  const [aiRoutes, setAiRoutes] = React.useState([])
  const [aiAlert, setAiAlert] = React.useState(null)
  const [aiMetrics, setAiMetrics] = React.useState(null)
  const [showAiMode, setShowAiMode] = React.useState(false)
  const fileInputRef = React.useRef(null)

  const eta = React.useMemo(
    () =>
      new Date(Date.UTC(2026, 7, 23 + Math.max(0, 4 - events))).toLocaleDateString('en-GB', {
        day: '2-digit',
        month: 'short',
        year: 'numeric',
      }),
    [events],
  )

  const staticRoutes = [
    { name: 'Balanced', mode: 'Road + Ocean', cost: 43000, hours: 52, reliability: 92 },
    { name: 'Lowest cost', mode: 'Rail + Ocean', cost: 35000, hours: 70, reliability: 80 },
  ]

  const congestion = Math.round(dwell * 1.15)
  const activeRoute = (showAiMode && aiRoutes.length > 0 ? aiRoutes[selected] : staticRoutes[railClosed ? 0 : selected]) || staticRoutes[0]
  const displayRoutes = showAiMode && aiRoutes.length > 0 ? aiRoutes : staticRoutes
  const summaryStats = [
    { label: 'Rows ingested', value: uploadedData.length ? String(uploadedData.length) : '0' },
    { label: 'Dwell risk', value: `${congestion}h` },
    { label: 'Reliability', value: `${activeRoute.reliability}%` },
    { label: 'Events', value: String(events) },
  ]

  const ingestedPreview = uploadedData.slice(0, 5)

  const ingestFile = async (event) => {
    const file = event.target.files?.[0]
    if (!file) return

    const accepted = /\.(csv|xlsx|xls)$/i.test(file.name)
    if (!accepted) {
      setError('Please upload a CSV or Excel file (.csv, .xlsx, .xls).')
      return
    }

    try {
      const buffer = await file.arrayBuffer()
      const workbook = XLSX.read(buffer, { type: 'array' })
      const rows = []

      workbook.SheetNames.forEach((sheetName) => {
        const worksheet = workbook.Sheets[sheetName]
        const values = XLSX.utils.sheet_to_json(worksheet, { defval: '', raw: false })
        if (Array.isArray(values)) rows.push(...values)
      })

      if (!rows.length) {
        throw new Error('The uploaded file does not contain any readable rows.')
      }

      const preview = rows.slice(0, 5).map((row) => JSON.stringify(row)).join(' | ')
      setUploadedFileName(file.name)
      setUploadedData(rows)
      setIngestSummary(`Imported ${rows.length} rows from ${file.name}. Preview: ${preview}`)
      setError('')
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Unable to read the uploaded file.')
    }
  }

  const ask = async () => {
    setLoading(true)
    setError('')
    setBrief('')

    const baseContext = tab === 'E12'
      ? `Shipment SHP-IN-2026-00841, ocean import from Singapore to Nhava Sheva. Last confirmed event: transshipment arrival. Independent arrival estimate: ${eta}. Observed events: ${events}. Predicted terminal dwell: ${congestion} hours. Carrier comparison is under review.`
      : `Route planning from Pune Plant to Mundra. Selected route: ${activeRoute.name}, ${activeRoute.mode}, INR ${activeRoute.cost}, ${activeRoute.hours} hours, reliability ${activeRoute.reliability}%. Rail closure recorded: ${railClosed ? 'yes' : 'no'}. Drayage vehicle capacity: 10. Two appointment slots currently free. Human approval is required before rerouting.`

    const importedContext = uploadedData.length
      ? `Uploaded import file: ${uploadedFileName}. Ingested dataset rows: ${uploadedData.length}. Data preview: ${JSON.stringify(uploadedData.slice(0, 10)).slice(0, 4000)}`
      : ''

    const context = [baseContext, importedContext].filter(Boolean).join('\n\n')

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

  const generateRecommendations = async () => {
    setLoading(true)
    setError('')
    setBrief('')
    setShowAiMode(true)

    const importedContext = uploadedData.length
      ? `Uploaded shipment data: ${uploadedFileName} with ${uploadedData.length} rows. Sample: ${JSON.stringify(uploadedData.slice(0, 5)).slice(0, 2000)}`
      : 'No shipment data uploaded yet.'

    const recommendationPrompt = tab === 'E12'
      ? `Based on this tracking data: Shipment SHP-IN-2026-00841, dwell forecast ${congestion}h, observed events ${events}. Uploaded data: ${importedContext}. 

Respond with ONLY valid JSON (no markdown, no extra text):
{
  "routes": [
    {"name": "string", "mode": "string", "cost": number, "hours": number, "reliability": number}
  ],
  "alert": {"title": "string", "message": "string", "action": "string"},
  "metrics": {"metric1": "value1", "metric2": "value2"}
}`
      : `For route planning from Pune to Mundra with current dwell ${dwell}h. Rail status: ${railClosed}. Uploaded data: ${importedContext}.

Respond with ONLY valid JSON (no markdown, no extra text):
{
  "routes": [
    {"name": "string", "mode": "string", "cost": number, "hours": number, "reliability": number}
  ],
  "alert": {"title": "string", "message": "string", "action": "string"},
  "metrics": {"capacity": "number", "slots": "number", "window": "string"}
}`

    try {
      const response = await fetch('/api/operations', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          module: tab,
          context: importedContext,
          question: recommendationPrompt,
        }),
      })

      const data = await response.json()
      if (!response.ok) throw new Error(data?.error || 'AI Recommendations unavailable.')

      // Parse JSON from AI response
      const jsonMatch = data.answer.match(/\{[\s\S]*\}/)
      if (jsonMatch) {
        const recommendations = JSON.parse(jsonMatch[0])
        if (recommendations.routes) setAiRoutes(recommendations.routes)
        if (recommendations.alert) setAiAlert(recommendations.alert)
        if (recommendations.metrics) setAiMetrics(recommendations.metrics)
        setBrief('✓ AI recommendations generated from your data')
      } else {
        throw new Error('Could not parse AI recommendations')
      }
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : 'Failed to generate recommendations.')
      setShowAiMode(false)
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
            <label>Available route choices {showAiMode ? '(AI-generated)' : '(baseline)'}</label>
            {displayRoutes.filter((_, index) => !railClosed || index === 0).map((route, index) => (
              <button key={route.name} className={`route ${route === activeRoute ? 'selected' : ''}`} onClick={() => setSelected(index)}>
                <b>{route.name}</b>
                <span>{route.mode}</span>
                <span>INR {route.cost.toLocaleString('en-IN')} · {route.hours}h · {route.reliability}% reliable</span>
              </button>
            ))}
            {!showAiMode && uploadedData.length > 0 && (
              <button style={{ marginTop: '12px', width: '100%', background: '#1f7a8c', color: 'white' }} onClick={generateRecommendations} disabled={loading}>
                {loading ? 'Generating...' : '🤖 Generate AI recommendations from uploaded data'}
              </button>
            )}
          </article>

          <article className="card">
            <label>Network alert</label>
            {showAiMode && aiAlert ? (
              <>
                <h2>{aiAlert.title}</h2>
                <p>{aiAlert.message}</p>
                <button onClick={() => alert(`Action: ${aiAlert.action}`)}>{aiAlert.action}</button>
              </>
            ) : (
              <>
                <h2>{railClosed ? 'Rail closure recorded' : 'Network clear'}</h2>
                <p>{railClosed ? 'The rail option is excluded. The balanced route remains available for review.' : 'No active disruption is limiting the selected network.'}</p>
                <button onClick={() => setRailClosed(!railClosed)}>{railClosed ? 'Clear closure' : 'Record rail closure'}</button>
              </>
            )}
          </article>

          <article className="card">
            <label>Drayage readiness</label>
            {showAiMode && aiMetrics ? (
              <>
                <h2>{aiMetrics.slots} slots free</h2>
                <p>Capacity {aiMetrics.capacity} · {aiMetrics.window}</p>
                <button onClick={() => alert('Appointment held for the selected operational plan.')}>Hold appointment</button>
              </>
            ) : (
              <>
                <h2>2 slots free</h2>
                <p>TRK1 · Capacity 10 · Dronagiri ICD appointment window 09:00–12:00</p>
                <button onClick={() => alert('Appointment held for the selected operational plan.')}>Hold appointment</button>
              </>
            )}
          </article>
        </section>
      )}

      <section className="upload-box">
        <div className="file-label" onClick={() => fileInputRef.current?.click()}>
          <span>📤 Upload {tab === 'E12' ? 'shipment tracking' : 'route planning'} data (.csv, .xlsx, .xls)</span>
          <input ref={fileInputRef} type="file" accept=".csv,.xlsx,.xls" onChange={ingestFile} />
        </div>
        <p style={{ color: '#667085', fontSize: '12px', margin: '8px 0 0' }}>
          {tab === 'E12' 
            ? 'Expected: Shipment ID, Origin, Destination, ETA, Status, Dwell Hours, Events'
            : 'Expected: Route ID, Origin, Destination, Mode, Cost, Duration, Reliability, Capacity'}
        </p>
        {ingestSummary && <p className="ingest-summary">{ingestSummary}</p>}
        {error && <p className="error">{error}</p>}
      </section>

      <section className="analytics-grid">
        <article className="card chart-card">
          <label>Operational mix</label>
          <DonutChart segments={[
            { label: 'On-time', value: Math.max(30, 100 - congestion / 2), color: '#1f7a8c' },
            { label: 'Delayed', value: Math.max(18, congestion / 3), color: '#f59e0b' },
            { label: 'Risk', value: Math.min(35, Math.max(12, events * 5)), color: '#ef4444' },
          ]} />
          <div className="chart-legend">
            <span><i style={{ background: '#1f7a8c' }} />On-time</span>
            <span><i style={{ background: '#f59e0b' }} />Delayed</span>
            <span><i style={{ background: '#ef4444' }} />Risk</span>
          </div>
        </article>

        <article className="card chart-card">
          <label>Performance radar</label>
          <SpiderChart
            values={[
              Math.min(100, 80 + (railClosed ? 8 : 0)),
              Math.min(100, 72 + events * 4),
              Math.min(100, 78 + (congestion > 90 ? 8 : 0)),
              Math.min(100, 84 - (selected === 1 ? 10 : 0)),
              Math.min(100, 88 - (dwell > 90 ? 12 : 0)),
            ]}
            labels={['Service', 'Dwell', 'Risk', 'Cost', 'Reliability']}
          />
        </article>
      </section>

      <section className="summary-grid">
        {summaryStats.map((stat) => (
          <article key={stat.label} className="card metric-card">
            <span>{stat.label}</span>
            <strong>{stat.value}</strong>
          </article>
        ))}
      </section>

      {ingestedPreview.length > 0 && (
        <section className="card table-card">
          <label>Imported data preview</label>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  {Object.keys(ingestedPreview[0]).map((key) => (
                    <th key={key}>{key}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {ingestedPreview.map((row, index) => (
                  <tr key={`${Object.values(row).join('-')}-${index}`}>
                    {Object.keys(row).map((key) => (
                      <td key={`${key}-${index}`}>{String(row[key] ?? '')}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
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
