import { useEffect, useMemo, useState } from 'react'
import { ApiClient } from './api'

const CUPS = ['accuracy', 'budget', 'speed', 'robustness']

export function App() {
  const [apiUrl, setApiUrl] = useState('http://localhost:8000')
  const [token, setToken] = useState('viewer-token')
  const [cup, setCup] = useState('accuracy')
  const [error, setError] = useState<string | null>(null)

  const [races, setRaces] = useState<any[]>([])
  const [raceId, setRaceId] = useState<string>('')
  const [raceDetail, setRaceDetail] = useState<any | null>(null)
  const [leaderboard, setLeaderboard] = useState<any[]>([])
  const [replays, setReplays] = useState<any[]>([])
  const [selectedReplay, setSelectedReplay] = useState<any | null>(null)
  const [reports, setReports] = useState<any[]>([])
  const [loading, setLoading] = useState(false)

  const client = useMemo(() => new ApiClient(apiUrl, token), [apiUrl, token])

  const loadRaces = async () => {
    try {
      setLoading(true)
      const res = await client.races()
      setRaces(res.data?.items ?? [])
      if (!raceId && (res.data?.items?.length ?? 0) > 0) {
        setRaceId(res.data?.items?.[0]?.race_id)
      }
    } catch (err: any) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const loadRaceContext = async (selectedRaceId: string) => {
    if (!selectedRaceId) return
    try {
      setLoading(true)
      const [raceRes, lbRes, replayRes, reportRes] = await Promise.all([
        client.race(selectedRaceId),
        client.leaderboard(selectedRaceId, cup),
        client.replays(selectedRaceId),
        client.reports(selectedRaceId)
      ])
      setRaceDetail(raceRes.data)
      setLeaderboard(lbRes.data?.items ?? [])
      setReplays(replayRes.data?.items ?? [])
      setReports(reportRes.data?.items ?? [])
      setSelectedReplay(null)
      setError(null)
    } catch (err: any) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadRaces()
  }, [apiUrl, token])

  useEffect(() => {
    if (raceId) loadRaceContext(raceId)
  }, [raceId, cup])

  const openReplay = async (queryRunId: string) => {
    try {
      setLoading(true)
      const res = await client.replay(raceId, queryRunId)
      setSelectedReplay(res.data)
    } catch (err: any) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const triggerReport = async () => {
    try {
      setLoading(true)
      await client.generateReport(raceId)
      await loadRaceContext(raceId)
    } catch (err: any) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="app">
      <div className="topbar">
        <div>
          <div className="title">RAG Kart Dashboard</div>
          <div className="subtitle">Race monitoring, cup leaderboard, replay diagnostics</div>
        </div>
        <div className="controls">
          <input value={apiUrl} onChange={(e) => setApiUrl(e.target.value)} placeholder="API URL" />
          <input value={token} onChange={(e) => setToken(e.target.value)} placeholder="Bearer token" />
          <select value={cup} onChange={(e) => setCup(e.target.value)}>
            {CUPS.map((item) => (
              <option key={item} value={item}>{item}</option>
            ))}
          </select>
          <button onClick={loadRaces}>Refresh Races</button>
        </div>
      </div>

      {error && <div className="error">{error}</div>}

      <div className="layout">
        <div className="panel">
          <h2>Race List</h2>
          <div className="list">
            {races.map((row) => (
              <div
                key={row.race_id}
                className={`item ${row.race_id === raceId ? 'active' : ''}`}
                onClick={() => setRaceId(row.race_id)}
              >
                <div><strong>{row.race_id}</strong></div>
                <div>{row.status}</div>
                <div>{row.dataset_version_id}</div>
              </div>
            ))}
          </div>
        </div>

        <div className="panel">
          <h2>Race Detail</h2>
          {loading && <div className="badge">Loading...</div>}
          {!raceDetail && !loading && <div className="badge">Select a race</div>}
          {raceDetail && (
            <>
              <div className="kv"><div>Race ID</div><div>{raceDetail.race_id}</div></div>
              <div className="kv"><div>Status</div><div>{raceDetail.status}</div></div>
              <div className="kv"><div>Dataset Version</div><div>{raceDetail.dataset_version_id}</div></div>
              <div className="kv"><div>Split Manifest</div><div>{raceDetail.split_manifest_id}</div></div>
              <div className="kv"><div>Seed</div><div>{raceDetail.seed}</div></div>
              <button onClick={triggerReport}>Generate Report</button>

              <h3 style={{ marginTop: 16 }}>Leaderboard ({cup})</h3>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>Rank</th>
                      <th>Strategy</th>
                      <th>Score</th>
                      <th>Eligible</th>
                      <th>Grounded</th>
                      <th>Faithful</th>
                      <th>Cost</th>
                      <th>P95</th>
                    </tr>
                  </thead>
                  <tbody>
                    {leaderboard.map((row) => (
                      <tr key={row.strategy_version_id}>
                        <td>{row.rank}</td>
                        <td>{row.strategy_version_id}</td>
                        <td>{row.score}</td>
                        <td>{String(row.eligible)}</td>
                        <td>{row.grounded_accuracy}</td>
                        <td>{row.faithfulness_coverage}</td>
                        <td>{row.cost_per_query}</td>
                        <td>{row.p95_latency_ms}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <h3 style={{ marginTop: 16 }}>Replay Explorer</h3>
              <div className="layout" style={{ gridTemplateColumns: '300px minmax(0,1fr)' }}>
                <div className="list">
                  {replays.map((row) => (
                    <div key={row.query_run_id} className="item" onClick={() => openReplay(row.query_run_id)}>
                      <div><strong>{row.query_run_id}</strong></div>
                      <div>{row.strategy_version_id}</div>
                      <div>{row.status}</div>
                    </div>
                  ))}
                </div>
                <div>
                  {!selectedReplay && <div className="badge">Choose replay entry</div>}
                  {selectedReplay && (
                    <>
                      <div className="kv"><div>Query</div><div>{selectedReplay.query}</div></div>
                      <div className="kv"><div>Strategy</div><div>{selectedReplay.strategy_version_id}</div></div>
                      <div className="kv"><div>Status</div><div>{selectedReplay.status}</div></div>
                      <h3>Trace</h3>
                      <pre>{JSON.stringify(selectedReplay.trace, null, 2)}</pre>
                      <h3>Metrics</h3>
                      <pre>{JSON.stringify(selectedReplay.metrics, null, 2)}</pre>
                    </>
                  )}
                </div>
              </div>

              <h3 style={{ marginTop: 16 }}>Report Artifacts</h3>
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>ID</th>
                      <th>Status</th>
                      <th>Type</th>
                      <th>Location</th>
                    </tr>
                  </thead>
                  <tbody>
                    {reports.map((row) => (
                      <tr key={row.report_artifact_id}>
                        <td>{row.report_artifact_id}</td>
                        <td>{row.status}</td>
                        <td>{row.artifact_type}</td>
                        <td>{row.location ?? ''}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  )
}