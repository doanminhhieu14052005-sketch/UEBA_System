import type { Alert, AlertDetail, Algorithm, DataSource, Job, Overview } from './types'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(path, init)
  if (!response.ok) {
    const body = await response.json().catch(() => ({}))
    throw new Error(body.detail || 'Không thể tải dữ liệu dashboard.')
  }
  return response.json() as Promise<T>
}

export const api = {
  overview: () => request<Overview>('/api/overview'),
  dataSources: () => request<DataSource[]>('/api/data-sources'),
  models: () => request<Algorithm[]>('/api/models'),
  alerts: (params: Record<string, string | number | undefined>) => {
    const query = new URLSearchParams()
    Object.entries(params).forEach(([key, value]) => value !== undefined && value !== '' && query.set(key, String(value)))
    return request<{ items: Alert[]; total: number; page: number; page_size: number; model: string }>(`/api/alerts?${query}`)
  },
  alert: (id: string) => request<AlertDetail>(`/api/alerts/${id}`),
  evaluate: (model: string) => request<Job>(`/api/evaluations/${model}`, { method: 'POST' }),
  job: (id: string) => request<Job>(`/api/jobs/${id}`),
}
