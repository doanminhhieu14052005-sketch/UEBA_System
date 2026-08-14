export type Metric = {
  precision_at_k: number | null
  k: number | null
  macro_recall: number | null
  incident_found: number | null
  incident_total: number | null
  incident_recall: number | null
  alerts_per_day: number | null
  top5_share: number | null
  concentrated_role: string | null
  role_lift: number | null
  n_observations: number | null
}

export type Algorithm = {
  id: string
  name: string
  family: string
  phase: string
  description: string
  signal: string
  recommendation: string
  status: 'pending' | 'evaluated' | 'ready' | 'review'
  status_label: string
  note: string
  metric: Metric | null
  score_available: boolean
  can_evaluate: boolean
  result_source: string | null
}

export type Alert = {
  id: string
  model: string
  user: string
  day: string
  score: number
  score_norm: number
  severity: string
}

export type AlertDetail = Alert & {
  model_name: string
  top_deviations: { feature: string; value: number; median: number; deviation: number }[]
  note: string
}

export type Overview = {
  environment: string
  total_algorithms: number
  evaluated_algorithms: number
  pending_algorithms: number
  alert_budget: number | null
  featured_model: Algorithm | null
  top_alert: Alert | null
  timeline: { day: string; alerts: number }[]
  pipeline: { label: string; state: string }[]
}

export type DataSource = {
  id: string
  name: string
  raw_label: string
  description: string
  usage: string
  raw_available: boolean
  parquet_available: boolean
  rows: number | null
  size_mb: number | null
}

export type Job = { id: string; model: string; status: 'queued' | 'running' | 'success' | 'error'; output?: string; error?: string }
