export type Envelope<T> = {
  request_id: string
  status: 'success' | 'error'
  data?: T
  errors?: Array<{ code: string; message: string }>
}

export class ApiClient {
  constructor(private baseUrl: string, private token: string) {}

  setToken(token: string) {
    this.token = token
  }

  async request<T>(path: string, init?: RequestInit): Promise<Envelope<T>> {
    const res = await fetch(`${this.baseUrl}${path}`, {
      ...init,
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${this.token}`,
        ...(init?.headers ?? {})
      }
    })
    const body = (await res.json()) as Envelope<T>
    if (!res.ok) throw new Error(body.errors?.[0]?.message ?? `HTTP ${res.status}`)
    return body
  }

  races() {
    return this.request<{ items: any[] }>('/api/v1/races')
  }

  race(raceId: string) {
    return this.request<any>(`/api/v1/races/${raceId}`)
  }

  leaderboard(raceId: string, cup: string) {
    return this.request<{ items: any[] }>(`/api/v1/races/${raceId}/leaderboard?cup=${cup}`)
  }

  replays(raceId: string, strategyVersionId?: string) {
    const query = strategyVersionId ? `?strategy_version_id=${encodeURIComponent(strategyVersionId)}` : ''
    return this.request<{ items: any[] }>(`/api/v1/races/${raceId}/replays${query}`)
  }

  replay(raceId: string, queryRunId: string) {
    return this.request<any>(`/api/v1/races/${raceId}/replays/${queryRunId}`)
  }

  reports(raceId: string) {
    return this.request<{ items: any[] }>(`/api/v1/races/${raceId}/reports`)
  }

  generateReport(raceId: string) {
    return this.request<any>(`/api/v1/races/${raceId}/reports`, {
      method: 'POST',
      body: JSON.stringify({})
    })
  }
}