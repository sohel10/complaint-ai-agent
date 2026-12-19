import { useState, useEffect } from 'react'
import ReactMarkdown from 'react-markdown'
import { BarChart, Bar, LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, Cell, Legend } from 'recharts'
import './App.css'

const API = 'http://localhost:8000'

export default function App() {
  const [tab, setTab] = useState('dashboard')
  const [summary, setSummary] = useState(null)
  const [question, setQuestion] = useState('')
  const [answer, setAnswer] = useState(null)
  const [loading, setLoading] = useState(false)
  const [traceStep, setTraceStep] = useState(-1)
  const [elapsedMs, setElapsedMs] = useState(0)
  const [logs, setLogs] = useState([])

  useEffect(() => {
    fetch(`${API}/summary`).then(r => r.json()).then(setSummary).catch(() => {})
  }, [])

  useEffect(() => {
    if (tab === 'monitoring') {
      const load = () => fetch(`${API}/requests?limit=30`).then(r => r.json()).then(setLogs).catch(() => {})
      load()
      const id = setInterval(load, 5000)
      return () => clearInterval(id)
    }
  }, [tab])

  const ask = async () => {
    if (!question.trim()) return
    setLoading(true); setAnswer(null); setTraceStep(0); setElapsedMs(0)
    const t0 = Date.now()
    const timer = setInterval(() => setElapsedMs(Date.now() - t0), 100)
    const stepper = setInterval(() => setTraceStep(s => s < 3 ? s + 1 : s), 800)
    try {
      const r = await fetch(`${API}/ask`, { method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify({ question }) })
      setAnswer(await r.json())
      clearInterval(timer); clearInterval(stepper)
    } catch(e) { setAnswer({ answer:'Error: ' + e.message }); clearInterval(timer); clearInterval(stepper) }
    setLoading(false); setTraceStep(4)
  }

  const examples = [
    'How many complaints are about POWER TRAIN?',
    'What problems do complaints describe with doors?',
    'What is the average repair cost per complaint?'
  ]

  const agents = [
    { num: 1, name: 'Router Agent', desc: 'Classifies the question and selects the right specialist path: data, text, or abstain.', color: '#3b82f6' },
    { num: 2, name: 'Data Agent', desc: 'Runs pandas queries against 10,476 complaints. Returns exact counts and averages.', color: '#e8a33d' },
    { num: 3, name: 'Text Agent', desc: 'Searches complaint narratives by keyword. Returns claims with direct quotes.', color: '#22c55e' },
    { num: 4, name: 'Verifier Agent', desc: 'Checks every claim against the source document. Rejects hallucinated content.', color: '#a855f7' },
  ]

  const kpis = summary ? [
    { label: 'Complaints', value: summary.total?.toLocaleString() },
    { label: 'Crashes', value: summary.crashes?.toLocaleString() },
    { label: 'Fires', value: summary.fires?.toLocaleString() },
    { label: 'Deaths', value: summary.deaths },
    { label: 'Injuries', value: summary.injuries?.toLocaleString() },
  ] : []

  const avgMs = logs.length ? Math.round(logs.reduce((s,l) => s + (l.ms||0), 0) / logs.length) : 0
  const verified = logs.filter(l => (l.claims||0) > 0).length
  const abstained = logs.filter(l => (l.path||'').includes('abstain')).length
  const retried = logs.filter(l => (l.attempts||0) > 1).length

  return (
    <div className="app">
      <header className="hero">
        <p className="subtitle">Multi-Agent Orchestration with LangGraph + AWS Bedrock</p>
        <h1>Complaint Intelligence Agent</h1>
        <p className="hero-desc">Four AI agents work together to answer questions about NHTSA vehicle complaints. A supervisor routes each question, specialists extract or compute the answer, and a verifier blocks hallucinations before they reach the user.</p>
      </header>

      <div className="divider" />

      <section className="pipeline">
        {agents.map((a, i) => (
          <div key={a.num} className="agent-row">
            <div className="agent-card">
              <span className="agent-num" style={{ background: a.color }}>{a.num}</span>
              <h3>{a.name}</h3>
              <p>{a.desc}</p>
            </div>
            {i < agents.length - 1 && <span className="arrow">→</span>}
          </div>
        ))}
      </section>

      <div className="supervisor-bar">
        <span className="dot" /> Supervisor Agent orchestrates all four · bounded retries · step limits enforced
      </div>

      <div className="divider" />

      {kpis.length > 0 && (
        <section className="kpi-row">
          {kpis.map(k => (
            <div key={k.label} className="kpi-item">
              <span className="kpi-val">{k.value}</span>
              <span className="kpi-label">{k.label}</span>
            </div>
          ))}
        </section>
      )}

      <div className="divider" />

      <nav className="tabs">
        {['dashboard','ask','monitoring'].map(t => (
          <button key={t} className={tab === t ? 'tab active' : 'tab'} onClick={() => setTab(t)}>
            {t.charAt(0).toUpperCase() + t.slice(1)}
          </button>
        ))}
      </nav>

      {tab === 'dashboard' && summary && (
        <section className="content">
          <h2>Complaints by component</h2>
          <div className="chart-box">
            <ResponsiveContainer width="100%" height={340}>
              <BarChart data={summary.components} layout="vertical" margin={{ left: 120, right: 20 }}>
                <XAxis type="number" tick={{ fill:'#8b8f98', fontSize:12 }} />
                <YAxis type="category" dataKey="name" tick={{ fill:'#e9e6df', fontSize:12 }} width={110} />
                <Tooltip contentStyle={{ background:'#171a21', border:'1px solid #262a33', color:'#e9e6df' }} />
                <Bar dataKey="count" radius={[0,3,3,0]}>
                  {(summary.components || []).map((_, i) => (
                    <Cell key={i} fill={i === 0 ? '#e8a33d' : '#3d4455'} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          <h2>Complaints by year</h2>
          <div className="chart-box">
            <ResponsiveContainer width="100%" height={260}>
              <LineChart data={summary.years} margin={{ left: 20, right: 20 }}>
                <XAxis dataKey="year" tick={{ fill:'#8b8f98', fontSize:12 }} />
                <YAxis tick={{ fill:'#8b8f98', fontSize:12 }} />
                <Tooltip contentStyle={{ background:'#171a21', border:'1px solid #262a33', color:'#e9e6df' }} />
                <Line type="monotone" dataKey="count" stroke="#e8a33d" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
          {summary.severity && (
            <>
              <h2>Crashes & fires by component</h2>
              <div className="chart-box">
                <ResponsiveContainer width="100%" height={340}>
                  <BarChart data={summary.severity} layout="vertical" margin={{ left: 120, right: 20 }}>
                    <XAxis type="number" tick={{ fill:'#8b8f98', fontSize:12 }} />
                    <YAxis type="category" dataKey="name" tick={{ fill:'#e9e6df', fontSize:12 }} width={110} />
                    <Tooltip contentStyle={{ background:'#171a21', border:'1px solid #262a33', color:'#e9e6df' }} />
                    <Bar dataKey="crashes" fill="#e8a33d" name="Crashes" radius={[0,3,3,0]} />
                    <Bar dataKey="fires" fill="#ef4444" name="Fires" radius={[0,3,3,0]} />
                    <Legend wrapperStyle={{ color:'#8b8f98' }} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </>
          )}
        </section>
      )}

      {tab === 'ask' && (
        <section className="content">
          <h2>Query the pipeline</h2>
          <div className="ask-box">
            <input placeholder="Ask about vehicle complaints..." value={question} onChange={e => setQuestion(e.target.value)} onKeyDown={e => e.key === 'Enter' && ask()} />
            <button className="run-btn" onClick={ask} disabled={loading}>{loading ? 'Running…' : 'Run'}</button>
          </div>
          <div className="examples">
            {examples.map(ex => (
              <button key={ex} onClick={() => { setQuestion(ex); }}>{ex}</button>
            ))}
          </div>

          {(loading || answer) && (
            <div className="result">
              <div className="agent-trace">
                {(() => {
                  const p = answer?.path || ""
                  const hasData = p.includes("data")
                  const hasText = p.includes("text")
                  const hasVerify = !p.includes("abstain") && hasText
                  const names = ["Router","Data Agent","Text Agent","Verifier"]
                  const icons = ["①","②","③","④"]
                  const steps = names.map((name, i) => {
                    let status = "wait"
                    if (answer) {
                      if (i===0) status="done"
                      else if (i===1) status=hasData?"done":"skip"
                      else if (i===2) status=hasText?"done":"skip"
                      else status=hasVerify?"done":"skip"
                    } else if (loading) {
                      if (i < traceStep) status="done"
                      else if (i === traceStep) status="active"
                    }
                    return { name, status, icon: icons[i] }
                  })
                  return steps.map((s, i) => (
                    <div key={i} className={'trace-step ' + s.status}>
                      <span className="trace-icon">{s.status === 'done' ? '✓' : s.status === 'active' ? '⟳' : s.status === 'skip' ? '–' : '…'}</span>
                      <span className="trace-name">{s.name}</span>
                    </div>
                  ))
                })()}
              </div>
              <div className="trace-timer">{(elapsedMs/1000).toFixed(1)}s</div>

              {answer && (
                <>
                  <div className="trace-meta">
                    <span>Path: {answer.path}</span>
                    <span className={(answer.attempts || 1) > 1 ? "attempt-badge retried" : "attempt-badge"}>Attempt {answer.attempts || 1}{(answer.attempts || 1) > 1 ? " (retried)" : ""}</span>
                    {answer.terms_tried && <span> · Terms: {answer.terms_tried.join(', ')}</span>}
                  </div>

                  {answer.claims && answer.claims.length > 0 ? (
                    <div className="claims-section">
                      <h3>Verified claims ({answer.claims.length})</h3>
                      {answer.claims.map((c, i) => (
                        <div key={i} className="claim-card">
                          <div className="claim-header">
                            <span className="claim-badge">ODI {c.odiNumber}</span>
                            <span className="claim-verified">✓ Verified</span>
                          </div>
                          <p className="claim-text">{c.text || c.claim}</p>
                          <div className="claim-evidence">
                            <span className="evidence-label">Source quote</span>
                            <blockquote>{c.quote}</blockquote>
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="answer-text"><ReactMarkdown>{answer.answer}</ReactMarkdown></div>
                  )}

                  {answer.path === "vin agent" && answer.chart_components && answer.chart_components.length > 0 && (
                    <div className="vin-charts">
                      <h3>Complaint Breakdown</h3>
                      <div className="chart-row">
                        <div className="chart-box">
                          <h4>By Component</h4>
                          <ResponsiveContainer width="100%" height={250}>
                            <BarChart data={answer.chart_components} layout="vertical" margin={{left:80,right:20,top:5,bottom:5}}>
                              <XAxis type="number" stroke="#aaa" />
                              <YAxis type="category" dataKey="name" stroke="#aaa" width={75} tick={{fontSize:11}} />
                              <Tooltip contentStyle={{background:'#1e1e1e',border:'1px solid #444'}} />
                              <Bar dataKey="count" fill="#d4915e" radius={[0,4,4,0]} />
                            </BarChart>
                          </ResponsiveContainer>
                        </div>
                        <div className="chart-box">
                          <h4>By Year</h4>
                          <ResponsiveContainer width="100%" height={250}>
                            <LineChart data={answer.chart_years} margin={{left:10,right:20,top:5,bottom:5}}>
                              <XAxis dataKey="year" stroke="#aaa" />
                              <YAxis stroke="#aaa" />
                              <Tooltip contentStyle={{background:'#1e1e1e',border:'1px solid #444'}} />
                              <Line type="monotone" dataKey="count" stroke="#d4915e" strokeWidth={2} dot={{r:4,fill:'#d4915e'}} />
                            </LineChart>
                          </ResponsiveContainer>
                        </div>
                      </div>
                      {answer.severity && (
                        <div className="severity-row">
                          <div className="sev-card"><span className="sev-val">{answer.severity.crashes}</span><span className="sev-label">Crashes</span></div>
                          <div className="sev-card"><span className="sev-val">{answer.severity.fires}</span><span className="sev-label">Fires</span></div>
                          <div className="sev-card"><span className="sev-val">{answer.severity.injuries}</span><span className="sev-label">Injuries</span></div>
                          <div className="sev-card"><span className="sev-val">{answer.severity.deaths}</span><span className="sev-label">Deaths</span></div>
                        </div>
                      )}
                    </div>
                  )}
                </>
              )}
            </div>
          )}
        </section>
      )}

      {tab === 'monitoring' && (
        <section className="content">
          <h2>System health</h2>
          <div className="health-row">
            <div className="health-card"><span className="health-val">{avgMs.toLocaleString()} ms</span><span className="health-label">Avg response</span></div>
            <div className="health-card"><span className="health-val">{verified}</span><span className="health-label">Verified answers</span></div>
            <div className="health-card"><span className="health-val">{abstained}</span><span className="health-label">Abstained</span></div>
            <div className="health-card"><span className="health-val">{retried}</span><span className="health-label">Retried</span></div>
          </div>
          <h2>Recent queries</h2>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Time (UTC)</th><th>Question</th><th>Path</th><th>Claims</th><th>Attempts</th><th>Terms tried</th><th>ms</th></tr></thead>
              <tbody>
                {logs.map((l, i) => (
                  <tr key={i}>
                    <td className="mono">{(l.time||'').replace('T',' ').slice(0,19)}</td>
                    <td>{l.question}</td>
                    <td>{l.path}</td>
                    <td className="center">{l.claims ?? ''}</td>
                    <td className="center">{l.attempts ?? ''}</td>
                    <td>{(l.terms_tried||[]).join(', ')}</td>
                    <td className="mono right">{(l.ms||0).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {summary.severity && (
            <>
              <h2>Crashes & fires by component</h2>
              <div className="chart-box">
                <ResponsiveContainer width="100%" height={340}>
                  <BarChart data={summary.severity} layout="vertical" margin={{ left: 120, right: 20 }}>
                    <XAxis type="number" tick={{ fill:'#8b8f98', fontSize:12 }} />
                    <YAxis type="category" dataKey="name" tick={{ fill:'#e9e6df', fontSize:12 }} width={110} />
                    <Tooltip contentStyle={{ background:'#171a21', border:'1px solid #262a33', color:'#e9e6df' }} />
                    <Bar dataKey="crashes" fill="#e8a33d" name="Crashes" radius={[0,3,3,0]} />
                    <Bar dataKey="fires" fill="#ef4444" name="Fires" radius={[0,3,3,0]} />
                    <Legend wrapperStyle={{ color:'#8b8f98' }} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </>
          )}
        </section>
      )}

      <footer>NHTSA complaints · 10,476 records · LangGraph + Claude Haiku · Sohel Ahmed</footer>
    </div>
  )
}
