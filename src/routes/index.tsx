import { useMemo, useState } from 'react'
import { createFileRoute } from '@tanstack/react-router'
import * as XLSX from 'xlsx'
import { getOperationsBrief } from '../server/operations'

type RouteOption = { name: string; mode: string; cost: number; hours: number; reliability: number }
const routes: RouteOption[] = [
  { name: 'Balanced', mode: 'Road + Ocean', cost: 43000, hours: 52, reliability: 92 },
  { name: 'Lowest cost', mode: 'Rail + Ocean', cost: 35000, hours: 70, reliability: 80 },
]

function renderMarkdownBrief(markdown: string) {
  const escapeHtml = (value: string) => value
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')

  const withEmphasis = escapeHtml(markdown)
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')

  const lines = withEmphasis.split('\n')
  const output: string[] = []
  let listType: 'ul' | 'ol' | null = null
  let listItems: string[] = []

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

export const Route = createFileRoute('/')({ component: OperationsHome })

function OperationsHome() {
  const [tab, setTab] = useState<'E12' | 'E10'>('E12')
  const [dwell, setDwell] = useState(60)
  const [events, setEvents] = useState(4)
  const [selected, setSelected] = useState(0)
  const [railClosed, setRailClosed] = useState(false)
  const [question, setQuestion] = useState('What should the operations team do next?')
  const [brief, setBrief] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [uploadedFileName, setUploadedFileName] = useState('')
  const [uploadedData, setUploadedData] = useState<Record<string, unknown>[]>([])
  const [ingestSummary, setIngestSummary] = useState('')
  const eta = useMemo(() => new Date(Date.UTC(2026, 7, 23 + Math.max(0, 4 - events))).toLocaleDateString('en-GB', { day: '2-digit', month: 'short', year: 'numeric' }), [events])
  const congestion = Math.round(dwell * 1.15)
  const activeRoute = railClosed ? routes[0] : routes[selected]

  const ingestFile = async (event: React.ChangeEvent<HTMLInputElement>) => {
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
      const rows: Record<string, unknown>[] = []

      workbook.SheetNames.forEach((sheetName) => {
        const worksheet = workbook.Sheets[sheetName]
        const values = XLSX.utils.sheet_to_json<Record<string, unknown>>(worksheet, { defval: '', raw: false })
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
    setLoading(true); setError(''); setBrief('')
    const baseContext = tab === 'E12'
      ? `Shipment SHP-IN-2026-00841, ocean import from Singapore to Nhava Sheva. Last confirmed event: transshipment arrival. Independent arrival estimate: ${eta}. Observed events: ${events}. Predicted terminal dwell: ${congestion} hours. Carrier comparison is under review.`
      : `Route planning from Pune Plant to Mundra. Selected route: ${activeRoute.name}, ${activeRoute.mode}, INR ${activeRoute.cost}, ${activeRoute.hours} hours, reliability ${activeRoute.reliability}%. Rail closure recorded: ${railClosed ? 'yes' : 'no'}. Drayage vehicle capacity: 10. Two appointment slots currently free. Human approval is required before rerouting.`
    const importedContext = uploadedData.length ? `Uploaded import file: ${uploadedFileName}. Ingested dataset rows: ${uploadedData.length}. Data preview: ${JSON.stringify(uploadedData.slice(0, 10)).slice(0, 4000)}` : ''
    const context = [baseContext, importedContext].filter(Boolean).join('\n\n')
    try { const result = await getOperationsBrief({ data: { module: tab, context, question } }); setBrief(result.answer) }
    catch (reason) { setError(reason instanceof Error ? reason.message : 'Operations Copilot is unavailable.') }
    finally { setLoading(false) }
  }
  return <main>
    <header><div><b>Ralixar</b><span> EXIM OPERATIONS</span></div><nav><button className={tab === 'E12' ? 'active' : ''} onClick={() => setTab('E12')}>Tracking · E12</button><button className={tab === 'E10' ? 'active' : ''} onClick={() => setTab('E10')}>Planning · E10</button></nav></header>
    <section className="hero"><p className="eyebrow">{tab === 'E12' ? 'Predictive shipment tracking' : 'Intermodal route planning'}</p><h1>{tab === 'E12' ? 'See what is moving, late, and needs attention.' : 'Choose routes with cost, time, and risk made clear.'}</h1><p>Start with the current operational data, adjust a factor only when new information arrives, then ask for a decision brief in plain language.</p></section>
    {tab === 'E12' ? <section className="grid">
      <article className="card wide"><label>Shipment</label><h2>SHP-IN-2026-00841</h2><p>Singapore (SGSIN) → Nhava Sheva (INNSA) · Ocean import</p><ol><li><b>Confirmed</b> · Gated in at origin · 06 Aug</li><li><b>Confirmed</b> · Arrived at transshipment hub · 14 Aug</li><li><b>Predicted</b> · Destination arrival · {eta}</li></ol></article>
      <article className="card"><label>Independent arrival estimate</label><h2>{eta}</h2><p>Confidence: {Math.min(95, 64 + events * 6)}% · Based on {events} observed events</p><input aria-label="Observed events" type="range" min="1" max="6" value={events} onChange={(e) => setEvents(Number(e.target.value))} /></article>
      <article className="card"><label>Port congestion forecast</label><h2>{congestion} hours</h2><p>{congestion > 96 ? 'High' : 'Moderate'} expected dwell at JNPT Nhava Sheva</p><input aria-label="Recent median dwell" type="range" min="24" max="160" value={dwell} onChange={(e) => setDwell(Number(e.target.value))} /></article>
    </section> : <section className="grid">
      <article className="card wide"><label>Available route choices</label>{routes.filter((_, index) => !railClosed || index === 0).map((route, index) => <button key={route.name} className={`route ${route === activeRoute ? 'selected' : ''}`} onClick={() => setSelected(index)}><b>{route.name}</b><span>{route.mode}</span><span>INR {route.cost.toLocaleString('en-IN')} · {route.hours}h · {route.reliability}% reliable</span></button>)}</article>
      <article className="card"><label>Network alert</label><h2>{railClosed ? 'Rail closure recorded' : 'Network clear'}</h2><p>{railClosed ? 'The rail option is excluded. The balanced route remains available for review.' : 'No active disruption is limiting the selected network.'}</p><button onClick={() => setRailClosed(!railClosed)}>{railClosed ? 'Clear closure' : 'Record rail closure'}</button></article>
      <article className="card"><label>Drayage readiness</label><h2>2 slots free</h2><p>TRK1 · Capacity 10 · Dronagiri ICD appointment window 09:00–12:00</p><button onClick={() => alert('Appointment held for the selected operational plan.')}>Hold appointment</button></article>
    </section>}
    <section className="copilot"><div><p className="eyebrow">Operations Copilot · {tab}</p><h2>Ask anything about this {tab === 'E12' ? 'shipment' : 'plan'}.</h2><p>The answer uses the state on this screen and recommends actions; it never books or reroutes autonomously.</p></div><div className="upload-box"><label className="file-label"><span>{uploadedFileName ? `Imported: ${uploadedFileName}` : 'Import CSV or Excel'}</span><input type="file" accept=".csv,.xlsx,.xls" onChange={ingestFile} /></label>{ingestSummary && <p className="ingest-summary">{ingestSummary}</p>}</div><textarea value={question} onChange={(e) => setQuestion(e.target.value)} /><div className="prompts"><button onClick={() => setQuestion('What should the operations team do next?')}>What should I do next?</button><button onClick={() => setQuestion('What is the highest operational risk?')}>What is the biggest risk?</button><button onClick={ask} disabled={loading}>{loading ? 'Preparing brief…' : 'Get operations brief'}</button></div>{brief && <div className="markdown" dangerouslySetInnerHTML={{ __html: renderMarkdownBrief(brief) }} />}{error && <p className="error">{error}</p>}</section>
  </main>
}
