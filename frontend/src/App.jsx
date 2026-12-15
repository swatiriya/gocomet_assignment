import { useEffect, useState } from 'react'
import './App.css'

const money = value => value == null ? '—' : '₹' + value.toLocaleString('en-IN')
const stamp = seconds => new Date(seconds * 1000).toLocaleString('en-IN', {
  day: 'numeric', month: 'short', hour: 'numeric', minute: '2-digit', second: '2-digit'
})

function localTime(minutes) {
  const date = new Date(Date.now() + minutes * 60000)
  return new Date(date - date.getTimezoneOffset() * 60000).toISOString().slice(0, 16)
}

async function request(path, data, signal) {
  const response = await fetch('/api/rfqs' + path, {
    signal,
    method: data ? 'POST' : 'GET',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data)
  })
  if (!response.headers.get('content-type')?.includes('json'))
    throw new Error('Cannot reach FastAPI. Check the backend terminal.')
  const result = await response.json()
  if (!response.ok) {
    const error = result.detail
    if (Array.isArray(error)) throw new Error(error[0].loc.at(-1) + ' — ' + error[0].msg)
    throw new Error(error)
  }
  return result
}

function Field({ label, name, type = 'number', value, min = 1 }) {
  return <label>{label}
    <input required name={name} type={type} defaultValue={value}
      min={type === 'number' ? min : undefined} />
  </label>
}

function EntryForm({ id, onSave }) {
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [total, setTotal] = useState(0)

  async function save(event) {
    event.preventDefault()
    const form = event.currentTarget
    const data = Object.fromEntries(new FormData(form))
    if (!id) {
      for (const key of ['start', 'closing', 'deadline'])
        data[key] = Date.parse(data[key]) / 1000
    }
    setBusy(true)
    setError('')
    try {
      const result = await request(id ? '/' + id + '/bids' : '', data)
      form.reset()
      setTotal(0)
      onSave(id || result.id)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  function calculate(event) {
    if (!id) return
    const data = new FormData(event.currentTarget)
    setTotal(Number(data.get('freight')) + Number(data.get('origin')) + Number(data.get('destination')))
  }

  return <form onSubmit={save} onChange={calculate}>
    {id ? <>
      <h2>Submit a quote</h2>
      <Field label="Carrier name" name="carrier" type="text" />
      <Field label="Freight (₹)" name="freight" />
      <div className="pair">
        <Field label="Origin (₹)" name="origin" min={0} value={0} />
        <Field label="Destination (₹)" name="destination" min={0} value={0} />
        <Field label="Transit days" name="transit" />
        <Field label="Valid through" name="validity" type="date" />
      </div>
      <strong>Total {money(total)}</strong>
    </> : <>
      <h1>New RFQ</h1>
      <Field label="Route or reference" name="name" type="text" />
      <Field label="Pickup date" name="pickup" type="date" />
      <h2>British auction</h2>
      <Field label="Bidding starts" name="start" type="datetime-local" value={localTime(0)} />
      <div className="pair">
        <Field label="Bid close" name="closing" type="datetime-local" value={localTime(30)} />
        <Field label="Forced close" name="deadline" type="datetime-local" value={localTime(60)} />
      </div>
      <label>Extend when<select name="rule">
        <option>Any bid</option><option>Rank change</option><option>New leader</option>
      </select></label>
      <div className="pair">
        <Field label="Last X minutes" name="window" value={10} />
        <Field label="Add Y minutes" name="extra" value={5} />
      </div>
    </>}
    {error && <p role="alert">{error}</p>}
    <button disabled={busy}>{id ? 'Submit quote' : 'Create RFQ'}</button>
  </form>
}

function Status({ value }) {
  return <span className={value === 'Active' ? 'live' : 'tag'}>{value}</span>
}

function List({ rows }) {
  return <>
    <header><h1>Freight auctions</h1><a className="button" href="#new">+ New RFQ</a></header>
    {rows.length === 0 ? <section className="empty">
      <h2>No auctions yet</h2> Create an RFQ to start comparing carrier quotes.
    </section> : <section className="scroll"><table>
      <thead><tr><th>RFQ</th><th>Lowest bid</th><th>Bid close</th><th>Forced close</th><th>Status</th></tr></thead>
      <tbody>{rows.map(a => <tr key={a.id}>
        <td><a href={'#' + a.id}>#{a.id} · {a.name}</a></td>
        <td>{money(a.lowest)}</td><td>{stamp(a.closing)}</td><td>{stamp(a.deadline)}</td>
        <td><Status value={a.status} /></td>
      </tr>)}</tbody>
    </table></section>}
  </>
}

function Details({ auction: a, refresh }) {
  const history = [...a.bids].sort((x, y) => y.id - x.id)
  const remaining = a.closing - a.now
  return <>
    <header><h1>#{a.id} · {a.name}</h1><Status value={a.status} /></header>
    <div className="layout">
      <div>
        <section>
          <h2>Bid close · {stamp(a.closing)}</h2>
          {a.status === 'Active' && <strong>{Math.floor(remaining / 60)}m {remaining % 60}s left</strong>}
          <p>Start · {stamp(a.start)}<br />Forced close · {stamp(a.deadline)}<br />Pickup · {a.pickup}</p>
          {a.rule} in the last {a.window} min adds {a.extra} min, up to forced close.
        </section>
        <section>
          <h2>Carrier ranking</h2>
          {!a.leaders.length && 'Waiting for the first quote.'}
          {a.leaders.map((b, i) => <details key={b.id}>
            <summary>L{i + 1} · {b.carrier} <b>{money(b.total)}</b></summary>
            Freight {money(b.freight)} · Origin {money(b.origin)} · Destination {money(b.destination)}
            <br />{b.transit} days · Valid through {b.validity}
          </details>)}
        </section>
        <section>
          <h2>Activity</h2>
          {!history.length && 'No bids yet.'}
          {history.map(b => <article key={b.id}>
            <small>{stamp(b.submitted)}</small>
            <div>{b.carrier} quoted {money(b.total)}</div>
            {b.reason && <strong>{b.reason} · Close moved from {stamp(b.old_close)} to {stamp(b.new_close)}</strong>}
          </article>)}
        </section>
        {a.bids.length > 0 && <section className="scroll">
          <h2>All quotes · lowest first</h2>
          <table><thead><tr>{['Carrier','Total','Freight','Origin','Dest.','Days','Valid until'].map(x => <th key={x}>{x}</th>)}</tr></thead>
            <tbody>{a.bids.map(b => <tr key={b.id}>
              <td>{b.carrier}</td><td>{money(b.total)}</td><td>{money(b.freight)}</td>
              <td>{money(b.origin)}</td><td>{money(b.destination)}</td><td>{b.transit}</td><td>{b.validity}</td>
            </tr>)}</tbody>
          </table>
        </section>}
      </div>
      {a.status === 'Active' && <EntryForm id={a.id} onSave={refresh} />}
    </div>
  </>
}

export default function App() {
  const [page, setPage] = useState(location.hash.slice(1))
  const [result, setResult] = useState(null)
  const [version, setVersion] = useState(0)
  const [error, setError] = useState('')

  useEffect(() => {
    function navigate() {
      setPage(location.hash.slice(1))
      setResult(null)
      setError('')
    }
    window.addEventListener('hashchange', navigate)
    return () => window.removeEventListener('hashchange', navigate)
  }, [])

  useEffect(() => {
    if (page === 'new') return
    const controller = new AbortController()
    let timer
    async function load() {
      try {
        const data = await request(page ? '/' + encodeURIComponent(page) : '', undefined, controller.signal)
        setResult(data)
        setError('')
      } catch (err) {
        if (!controller.signal.aborted) setError(err.message)
      }
      if (!controller.signal.aborted) timer = setTimeout(load, page ? 1000 : 5000)
    }
    load()
    return () => {
      clearTimeout(timer)
      controller.abort()
    }
  }, [page, version])

  return <main>
    <nav><a href="#">Freight desk</a>{page && <a href="#">← All auctions</a>}</nav>
    {error && <p role="alert">{error}</p>}
    {page === 'new' ? <EntryForm onSave={id => { location.hash = id }} /> :
      result && (page ? <Details auction={result} refresh={() => setVersion(v => v + 1)} /> :
        <List rows={result} />)}
  </main>
}
