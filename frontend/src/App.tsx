import { useCallback, useEffect, useRef, useState, type DragEvent } from 'react'
import { detect, health, type DetectResult } from './api'

const ACCEPT = ['image/png', 'image/jpeg', 'image/webp', 'image/gif']

interface Check {
  id: number
  name: string
  previewUrl: string
  status: 'pending' | 'done' | 'error'
  result?: DetectResult
  error?: string
}

const LABEL: Record<string, string> = {
  SAFE: 'Safe',
  HATEFUL: 'Hateful',
  UNKNOWN: 'Unclear',
}

export default function App() {
  const [checks, setChecks] = useState<Check[]>([])
  const [selectedId, setSelectedId] = useState<number | null>(null)
  const [dragging, setDragging] = useState(false)
  const [backendUp, setBackendUp] = useState(true)
  const [notice, setNotice] = useState<string | null>(null)
  const [showRaw, setShowRaw] = useState(false)
  const nextId = useRef(1)
  const inputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    health().then(setBackendUp)
  }, [])

  const analyze = useCallback(async (file: File) => {
    if (!ACCEPT.includes(file.type)) {
      setNotice(`"${file.name}" isn't a PNG, JPEG, WebP or GIF image.`)
      return
    }
    setNotice(null)
    const id = nextId.current++
    const check: Check = { id, name: file.name || 'pasted image', previewUrl: URL.createObjectURL(file), status: 'pending' }
    setChecks((cs) => [check, ...cs])
    setSelectedId(id)
    setShowRaw(false)
    try {
      const result = await detect(file)
      setChecks((cs) => cs.map((c) => (c.id === id ? { ...c, status: 'done', result } : c)))
    } catch (e) {
      setChecks((cs) => cs.map((c) => (c.id === id ? { ...c, status: 'error', error: (e as Error).message } : c)))
    }
  }, [])

  const handleFiles = (files: FileList | null) => {
    if (!files) return
    Array.from(files).forEach(analyze)
  }

  // Paste an image from the clipboard anywhere on the page.
  useEffect(() => {
    const onPaste = (e: ClipboardEvent) => {
      const file = Array.from(e.clipboardData?.files ?? []).find((f) => f.type.startsWith('image/'))
      if (file) analyze(file)
    }
    window.addEventListener('paste', onPaste)
    return () => window.removeEventListener('paste', onPaste)
  }, [analyze])

  const onDrop = (e: DragEvent) => {
    e.preventDefault()
    setDragging(false)
    handleFiles(e.dataTransfer.files)
  }

  const selected = checks.find((c) => c.id === selectedId) ?? null
  const pendingCount = checks.filter((c) => c.status === 'pending').length

  return (
    <div className="app">
      <header className="header">
        <div className="brand">
          <span className="logo" aria-hidden="true">
            ⛨
          </span>
          <div>
            <h1>Meme Moderator</h1>
            <div className="muted small">Checks memes for hateful content with a local vision model</div>
          </div>
        </div>
        {pendingCount > 0 && <span className="pill">{pendingCount} analyzing…</span>}
      </header>

      {!backendUp && (
        <div className="alert error">
          Can't reach the backend. Start it with <code>.hfm/bin/python server.py</code>.
        </div>
      )}
      {notice && <div className="alert error">{notice}</div>}

      <div className="layout">
        <div className="main-col">
          <div
            className={`dropzone ${dragging ? 'dragging' : ''}`}
            onDragOver={(e) => {
              e.preventDefault()
              setDragging(true)
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
            onClick={() => inputRef.current?.click()}
            role="button"
            tabIndex={0}
            onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && inputRef.current?.click()}
          >
            <input
              ref={inputRef}
              type="file"
              accept={ACCEPT.join(',')}
              multiple
              hidden
              onChange={(e) => {
                handleFiles(e.target.files)
                e.target.value = ''
              }}
            />
            <div className="drop-icon">↑</div>
            <div>
              <b>Drop a meme here</b>, click to choose, or paste with <kbd>Ctrl</kbd>+<kbd>V</kbd>
            </div>
            <div className="muted small">PNG, JPEG, WebP or GIF · up to 15 MB</div>
          </div>

          {selected && (
            <article className="result">
              <div className="result-img">
                <img src={selected.previewUrl} alt={selected.name} />
              </div>
              <div className="result-body">
                <div className="result-name">{selected.name}</div>
                {selected.status === 'pending' && (
                  <div className="analyzing">
                    <span className="spinner" /> Analyzing… this can take a little while on a local model.
                  </div>
                )}
                {selected.status === 'error' && <div className="alert error">{selected.error}</div>}
                {selected.status === 'done' && selected.result && (
                  <>
                    <div className={`verdict ${selected.result.decision.toLowerCase()}`}>
                      {LABEL[selected.result.decision]}
                    </div>
                    <div className="muted small">Analyzed in {selected.result.seconds}s</div>
                    <h3>Analysis</h3>
                    <div className="analysis">{selected.result.analysis}</div>
                    <button className="link" onClick={() => setShowRaw((s) => !s)}>
                      {showRaw ? 'Hide' : 'Show'} full model response
                    </button>
                    {showRaw && <pre className="raw">{selected.result.raw}</pre>}
                  </>
                )}
              </div>
            </article>
          )}
        </div>

        <aside className="history">
          <h2>This session</h2>
          {checks.length === 0 ? (
            <div className="muted small">Checked memes will appear here.</div>
          ) : (
            <ul>
              {checks.map((c) => (
                <li key={c.id}>
                  <button
                    className={`history-item ${c.id === selectedId ? 'active' : ''}`}
                    onClick={() => {
                      setSelectedId(c.id)
                      setShowRaw(false)
                    }}
                  >
                    <img src={c.previewUrl} alt="" />
                    <span className="history-name">{c.name}</span>
                    {c.status === 'pending' && <span className="spinner small-spinner" />}
                    {c.status === 'error' && <span className="tag error-tag">Error</span>}
                    {c.status === 'done' && c.result && (
                      <span className={`tag ${c.result.decision.toLowerCase()}`}>{LABEL[c.result.decision]}</span>
                    )}
                  </button>
                </li>
              ))}
            </ul>
          )}
        </aside>
      </div>
    </div>
  )
}
