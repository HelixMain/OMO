import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type StagingRow } from '../api'
import { Icon } from '../components/Icon'

/**
 * Owner staging queue. Extraction jobs land here unlisted with CARD / book /
 * site / SID status. Approve connects the company to the public NostLink
 * directory (review-approve + publish in one action). Delete archives the
 * entry and its CARD submission first — nothing is hard-deleted.
 * Server-side owner/operator auth only; anonymous visitors get a refusal.
 */
export function StagingPage() {
  const [rows, setRows] = useState<StagingRow[] | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [busy, setBusy] = useState('')
  const [confirmDelete, setConfirmDelete] = useState('')

  async function refresh() {
    setLoading(true)
    try {
      const q = await api.stagingQueue()
      setRows(q.staging)
      setError('')
    } catch (e) {
      setRows(null)
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { void refresh() }, [])

  async function act(label: string, fn: () => Promise<unknown>, done: string) {
    setBusy(label); setNotice(''); setError('')
    try {
      await fn()
      await refresh()
      setNotice(done)
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e))
    } finally {
      setBusy('')
      setConfirmDelete('')
    }
  }

  const staged = (rows ?? []).filter((r) => !r.listed)
  const listed = (rows ?? []).filter((r) => r.listed)

  function stepPill(label: string, step: string) {
    const cls = step === 'ready' ? 'pill pill-ok' : step === 'failed' ? 'pill pill-bad' : step === 'running' ? 'pill pill-warn' : 'pill'
    return <span key={label} className={cls}>{label}: {step}</span>
  }

  function rowCard(r: StagingRow) {
    return (
      <article key={r.staging_id} className="glass" style={{ padding: '1rem 1.1rem', display: 'flex', flexDirection: 'column', gap: 8 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
          <div>
            <strong>{r.card.name ?? 'Unnamed company'}</strong>
            <span className="sub" style={{ marginLeft: 8, fontSize: '.72rem' }}>
              {r.card.id} · v{r.card.version} · {r.source}
            </span>
          </div>
          <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
            {r.listed
              ? <span className="pill pill-ok">in directory</span>
              : <span className="pill pill-warn">staged — not public</span>}
          </div>
        </div>
        <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
          {stepPill('CARD', r.pipeline.card)}
          {stepPill('Book', r.pipeline.book)}
          {stepPill('Site', r.pipeline.site)}
          {stepPill('SID agent', r.pipeline.sid)}
        </div>
        <div className="sub mono" style={{ fontSize: '.65rem', wordBreak: 'break-all', lineHeight: 1.6 }}>
          {r.staging_id} · extracted {r.created_at}
          {r.source_url ? <><br />source {r.source_url}</> : null}
          <br />card_hash {String(r.card.hash ?? '')}
        </div>
        {!r.listed && (
          <div style={{ display: 'flex', gap: '.5rem', flexWrap: 'wrap', marginTop: 4, alignItems: 'center' }}>
            <button
              className="btn btn-primary"
              disabled={!!busy}
              onClick={() => { void act(`approve:${r.staging_id}`, () => api.stagingApprove(r.staging_id), `${r.card.name ?? 'Company'} approved and connected to the public directory.`) }}
            >
              <Icon name="check" size={14} /> {busy === `approve:${r.staging_id}` ? 'Approving…' : 'Approve → directory'}
            </button>
            {confirmDelete === r.staging_id ? (
              <>
                <button
                  className="btn"
                  disabled={!!busy}
                  onClick={() => { void act(`delete:${r.staging_id}`, () => api.stagingDelete(r.staging_id), 'Archived and removed from staging. CARD data kept in archive.') }}
                >
                  {busy === `delete:${r.staging_id}` ? 'Archiving…' : 'Confirm delete (archives first)'}
                </button>
                <button className="btn btn-ghost" disabled={!!busy} onClick={() => setConfirmDelete('')}>Cancel</button>
              </>
            ) : (
              <button className="btn" disabled={!!busy} onClick={() => setConfirmDelete(r.staging_id)}>Delete</button>
            )}
          </div>
        )}
      </article>
    )
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-end', gap: 12, flexWrap: 'wrap' }}>
        <div>
          <h1 className="h1" style={{ margin: 0 }}>Staging — approve / delete</h1>
          <p className="sub" style={{ margin: '6px 0 0', fontSize: '.8rem' }}>
            Extracted companies sit here unlisted. Approve connects them to the public
            directory; delete archives the CARD first. Nothing is public until you approve.
          </p>
        </div>
        <div style={{ display: 'flex', gap: '.5rem', flexWrap: 'wrap' }}>
          <Link to="/onboard" className="btn btn-primary" style={{ textDecoration: 'none' }}>
            <Icon name="onboard" size={15} /> Extract a company
          </Link>
          <Link to="/review" className="btn btn-ghost" style={{ textDecoration: 'none' }}>Directory review</Link>
          <button className="btn" onClick={() => { void refresh() }} disabled={loading}>Refresh</button>
        </div>
      </div>

      {notice && <div role="status" className="pill pill-ok">{notice}</div>}
      {error && (
        <div role="alert" className="glass" style={{ padding: '1rem 1.2rem', borderColor: 'rgba(248,113,113,.35)' }}>
          <div style={{ color: 'var(--bad)', fontWeight: 700, marginBottom: 4 }}>Staging unavailable</div>
          <div className="sub" style={{ fontSize: '.78rem', wordBreak: 'break-word' }}>{error}</div>
        </div>
      )}
      {loading && !rows && <div className="sub" style={{ padding: '2rem 0' }}>Loading staging queue…</div>}

      {rows && (
        <>
          <section>
            <h2 className="h2" style={{ marginBottom: 10 }}>Awaiting approval ({staged.length})</h2>
            {staged.length === 0 && (
              <div className="glass" style={{ padding: '1.1rem' }}>
                <div className="sub">Nothing staged. Extract a company and it lands here for your approve/delete call.</div>
              </div>
            )}
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>{staged.map(rowCard)}</div>
          </section>
          {listed.length > 0 && (
            <section>
              <h2 className="h2" style={{ marginBottom: 10 }}>Approved into directory ({listed.length})</h2>
              <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>{listed.map(rowCard)}</div>
            </section>
          )}
        </>
      )}
    </div>
  )
}
