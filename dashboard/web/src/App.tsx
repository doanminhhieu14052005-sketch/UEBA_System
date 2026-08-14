import { useEffect, useMemo, useState } from 'react'
import {
  Activity, AlertTriangle, ArrowRight, BarChart3, Bot, CheckCircle2, ChevronRight,
  CircleDashed, Database, Eye, Filter, GitBranch, Info, Layers3, LineChart,
  LoaderCircle, Network, RefreshCw, Search, ShieldAlert, Sparkles, TimerReset,
  UserRound, X,
} from 'lucide-react'
import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from './api'
import type { Alert, AlertDetail, Algorithm, DataSource, Job, Overview } from './types'

type Page = 'overview' | 'algorithms' | 'alerts' | 'process'
const nav: { id: Page; label: string }[] = [
  { id: 'overview', label: 'Tổng quan báo cáo' }, { id: 'algorithms', label: 'So sánh thuật toán' },
  { id: 'alerts', label: 'Cảnh báo' }, { id: 'process', label: 'Phương pháp & giới hạn' },
]
const severityOptions = ['', 'Nghiêm trọng', 'Cao', 'Trung bình', 'Thấp']

const percent = (value: number | null | undefined, digits = 1) => value == null ? '—' : `${(value * 100).toFixed(digits)}%`
const dateText = (value: string) => new Intl.DateTimeFormat('vi-VN', { dateStyle: 'medium' }).format(new Date(value))
const scoreText = (value: number) => (value * 100).toFixed(1)

function Status({ model }: { model: Algorithm }) {
  return <span className={`status status-${model.status}`}><span />{model.status_label}</span>
}

function App() {
  const [page, setPage] = useState<Page>('overview')
  const [overview, setOverview] = useState<Overview | null>(null)
  const [models, setModels] = useState<Algorithm[]>([])
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)

  const refresh = async () => {
    setLoading(true)
    try {
      const [nextOverview, nextModels] = await Promise.all([api.overview(), api.models()])
      setOverview(nextOverview)
      setModels(nextModels)
      setError(null)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Không thể kết nối API local.')
    } finally { setLoading(false) }
  }
  useEffect(() => { void refresh() }, [])

  return <div className="app-shell">
    <header className="topbar">
      <button className="brand" onClick={() => setPage('overview')} aria-label="Mở tổng quan UEBA">UEBA</button>
      <nav aria-label="Điều hướng chính">{nav.map(item => <button key={item.id} className={page === item.id ? 'active' : ''} onClick={() => setPage(item.id)}>{item.label}</button>)}</nav>
      <div className="top-actions"><span className="env-chip"><CircleDashed size={14} /> Development</span><button className="icon-button" onClick={() => void refresh()} aria-label="Làm mới dữ liệu"><RefreshCw size={18} className={loading ? 'spin' : ''} /></button></div>
    </header>

    {error ? <section className="connection-error"><AlertTriangle size={20} /><div><strong>Chưa kết nối được API dashboard.</strong><p>{error}</p></div><button onClick={() => void refresh()}>Thử lại</button></section> : null}
    <main>
      {page === 'overview' && <OverviewPage overview={overview} models={models} goto={setPage} />}
      {page === 'algorithms' && <ReportShell section="So sánh thuật toán" title="Bảng so sánh kết quả phát hiện" summary="Các model được xếp hạng theo Precision@K trên cùng tập Development và cùng alert budget. Chọn một hàng để xem mô tả, metric và trạng thái artefact." meta={[['Phạm vi', overview?.environment ?? 'Development / CERT r4.2'], ['So sánh', 'Precision@K · Incident recall · Macro recall'], ['Model', `${models.length} thuật toán`]]}><AlgorithmsPage models={models} refresh={refresh} /></ReportShell>}
      {page === 'alerts' && <ReportShell section="Cảnh báo" title="Danh sách cảnh báo theo score" summary="Hiển thị các user-ngày thuộc Top-K của model được chọn. Bảng chỉ trình bày score và feature lệch chuẩn, không hiển thị nhãn insider." meta={[['Tập dữ liệu', overview?.environment ?? 'Development / CERT r4.2'], ['Phạm vi', `Top-${overview?.alert_budget?.toLocaleString('vi-VN') ?? 'K'} theo model`], ['Nguồn', 'Score artefact']]}><AlertsPage models={models} /></ReportShell>}
      {page === 'process' && <ReportShell section="Phương pháp" title="Quy trình xử lý và giới hạn đánh giá" summary="Mô tả luồng dữ liệu, cách xếp hạng và các điều kiện cần hoàn thành trước khi sử dụng kết quả ngoài môi trường development." meta={[['Đơn vị phân tích', 'User-ngày'], ['Dữ liệu', 'CERT r4.2'], ['Trạng thái', 'Development only']]}><ProcessPage /></ReportShell>}
    </main>
    <footer><strong>UEBA</strong><span>Báo cáo kỹ thuật · CERT r4.2 development · Không dùng để kết luận production</span></footer>
  </div>
}

function OverviewPage({ overview, models, goto }: { overview: Overview | null; models: Algorithm[]; goto: (page: Page) => void }) {
  const featured = overview?.featured_model
  const metric = featured?.metric
  const bestModel = [...models].filter(model => model.metric).sort((left, right) => (right.metric?.precision_at_k ?? 0) - (left.metric?.precision_at_k ?? 0))[0]
  const timeline = overview?.timeline.slice(-28) ?? []
  return <section className="report-page">
    <ReportHeader section="Tổng quan" title="Báo cáo đánh giá hệ thống UEBA" summary="Tổng hợp artefact phát hiện bất thường trên tập Development của CERT r4.2. Các chỉ số chỉ dùng để so sánh trong phạm vi thí nghiệm hiện tại." meta={[['Tập dữ liệu', overview?.environment ?? 'Development / CERT r4.2'], ['Alert budget', `Top-${overview?.alert_budget?.toLocaleString('vi-VN') ?? 'K'}`], ['Quan sát', metric?.n_observations?.toLocaleString('vi-VN') ?? '—']]} />
    <section className="report-summary-grid"><article className="panel report-summary"><h2>Tóm tắt kết quả</h2><dl className="report-list"><div><dt>Model có Precision@K cao nhất</dt><dd>{bestModel?.name ?? '—'} · {percent(bestModel?.metric?.precision_at_k)}</dd></div><div><dt>Model chuỗi thời gian đã đánh giá</dt><dd>{featured?.name ?? '—'} · incident recall {percent(metric?.incident_recall, 0)}</dd></div><div><dt>Model chờ train</dt><dd>{overview?.pending_algorithms ?? 0} / {overview?.total_algorithms ?? 7} thuật toán</dd></div></dl></article><article className="panel report-summary"><h2>Phạm vi báo cáo</h2><ul className="report-bullets"><li>Đơn vị phân tích: user-ngày.</li><li>Score được xếp hạng theo alert budget cố định.</li><li>Không dùng kết quả này làm locked test hoặc kết luận production.</li></ul></article></section>
    <section className="report-stat-grid"><Kpi icon={<Layers3 />} label="Thuật toán trong báo cáo" value={String(overview?.total_algorithms ?? models.length)} note={`${overview?.evaluated_algorithms ?? 0} đã có metric`} tone="indigo" /><Kpi icon={<CheckCircle2 />} label="Artefact có score" value={String(models.filter(model => model.score_available).length)} note="Có thể mở Alert Explorer" tone="green" /><Kpi icon={<ShieldAlert />} label="Alert budget" value={overview?.alert_budget?.toLocaleString('vi-VN') ?? '—'} note="Áp dụng cho mỗi model" tone="navy" /><Kpi icon={<Activity />} label="Incident recall" value={percent(metric?.incident_recall, 0)} note={featured?.name ?? 'Model chuỗi thời gian'} tone="amber" /></section>
    <section className="dashboard-grid report-grid"><article className="panel timeline-panel"><div className="panel-title"><div><p className="eyebrow small"><LineChart size={14} /> Phân bố theo thời gian</p><h2>Số alert theo ngày</h2></div><span className="legend"><i /> {featured?.name} · Top-{metric?.k ?? 'K'}</span></div><div className="chart-wrap">{timeline.length ? <ResponsiveContainer width="100%" height="100%"><AreaChart data={timeline}><defs><linearGradient id="alertFill" x1="0" x2="0" y1="0" y2="1"><stop offset="0%" stopColor="#6366F1" stopOpacity={0.20}/><stop offset="100%" stopColor="#6366F1" stopOpacity={0.01}/></linearGradient></defs><CartesianGrid vertical={false} stroke="#E2E8F0"/><XAxis dataKey="day" tickFormatter={value => String(value).slice(5)} tickLine={false} axisLine={false} minTickGap={28}/><YAxis allowDecimals={false} tickLine={false} axisLine={false} width={25}/><Tooltip labelFormatter={value => dateText(String(value))}/><Area type="monotone" dataKey="alerts" stroke="#6366F1" strokeWidth={2} fill="url(#alertFill)" /></AreaChart></ResponsiveContainer> : <EmptyChart text="Chưa có score cho biểu đồ." />}</div></article><article className="panel pipeline-panel"><div className="panel-title"><div><p className="eyebrow small"><GitBranch size={14} /> Quy trình dữ liệu</p><h2>Trạng thái pipeline</h2></div><button className="text-button" onClick={() => goto('process')}>Xem phương pháp <ChevronRight size={16}/></button></div><div className="pipeline-list">{(overview?.pipeline ?? []).map((item, index) => <div className="pipeline-step" key={item.label}><span className="step-index">0{index + 1}</span><div><strong>{item.label}</strong><small>{item.state}</small></div>{index < 3 ? <ArrowRight size={16} /> : <CheckCircle2 size={18} className="green" />}</div>)}</div></article></section>
    <section className="panel model-strip"><div className="panel-title"><div><p className="eyebrow small"><Bot size={14} /> Danh mục model</p><h2>Tình trạng artefact</h2></div><button className="text-button" onClick={() => goto('algorithms')}>Mở bảng so sánh <ChevronRight size={16}/></button></div><div className="model-strip-grid">{models.map(model => <button key={model.id} className="mini-model" onClick={() => goto('algorithms')}><Status model={model}/><strong>{model.name}</strong><span>{model.metric ? `P@K ${percent(model.metric.precision_at_k)}` : model.note}</span></button>)}</div></section>
  </section>
}

function ReportHeader({ section, title, summary, meta }: { section: string; title: string; summary: string; meta: [string, string][] }) { return <header className="report-header"><div><p className="eyebrow"><BarChart3 size={15} /> {section}</p><h1>{title}</h1><p>{summary}</p></div><dl className="report-meta">{meta.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl></header> }
function ReportShell({ section, title, summary, meta, children }: { section: string; title: string; summary: string; meta: [string, string][]; children: React.ReactNode }) { return <section className="report-shell"><ReportHeader section={section} title={title} summary={summary} meta={meta} />{children}</section> }

function Kpi({ icon, label, value, note, tone }: { icon: React.ReactNode; label: string; value: string; note: string; tone: string }) { return <article className={`kpi ${tone}`}><span className="kpi-icon">{icon}</span><div><small>{label}</small><strong>{value}</strong><p>{note}</p></div></article> }
function EmptyChart({ text }: { text: string }) { return <div className="empty-chart"><BarChart3 size={28}/><span>{text}</span></div> }

function AlgorithmsPage({ models, refresh }: { models: Algorithm[]; refresh: () => Promise<void> }) {
  const [selected, setSelected] = useState<string>('lstm_vae')
  const [job, setJob] = useState<Job | null>(null)
  const selectedModel = models.find(model => model.id === selected) ?? models[0]
  const orderedModels = useMemo(() => [...models].sort((left, right) => {
    const leftScore = left.metric?.precision_at_k ?? -1
    const rightScore = right.metric?.precision_at_k ?? -1
    return rightScore - leftScore
  }), [models])
  const comparable = useMemo(() => orderedModels.filter(model => model.metric).map(model => ({
    name: model.id === 'lof' ? 'LOF' : model.id === 'lstm_vae' ? 'LSTM-VAE' : model.name,
    precision: Number(((model.metric?.precision_at_k ?? 0) * 100).toFixed(2)),
    recall: Number(((model.metric?.incident_recall ?? 0) * 100).toFixed(2)),
  })), [orderedModels])

  useEffect(() => {
    if (!job || !['queued', 'running'].includes(job.status)) return
    const timer = window.setTimeout(() => api.job(job.id).then(next => { setJob(next); if (next.status === 'success') void refresh() }).catch(() => undefined), 1200)
    return () => window.clearTimeout(timer)
  }, [job, refresh])

  const evaluate = async () => {
    if (!selectedModel) return
    try { setJob(await api.evaluate(selectedModel.id)) } catch (err) { setJob({ id: 'error', model: selectedModel.id, status: 'error', error: err instanceof Error ? err.message : 'Không thể chạy đánh giá.' }) }
  }

  return <section className="page-section"><div className="page-intro"><p className="eyebrow"><Sparkles size={15} /> Benchmark development</p><h1>So sánh để chọn<br /><em>đúng tín hiệu bất thường.</em></h1><p>Tất cả model được đối chiếu trên cùng alert budget. Dấu “—” nghĩa là chưa train, không phải hiệu năng bằng 0.</p></div>
    <div className="benchmark-layout"><article className="panel benchmark-panel"><div className="panel-title"><div><p className="eyebrow small"><BarChart3 size={14}/> Bảng so sánh</p><h2>Benchmark chín thuật toán</h2></div><span className="metric-note">Sắp theo Precision@K</span></div><div className="benchmark-scroll"><table className="benchmark-table"><thead><tr><th>#</th><th>Thuật toán</th><th>Precision@K</th><th>Incident recall</th><th>Macro recall</th><th>Score</th><th>Trạng thái</th><th /></tr></thead><tbody>{orderedModels.map((model, index) => <tr key={model.id} className={selected === model.id ? 'selected-benchmark' : ''} onClick={() => setSelected(model.id)}><td className="benchmark-rank">{model.metric ? index + 1 : '—'}</td><td><strong>{model.name}</strong><span>{model.family} · {model.phase}</span></td><td className="benchmark-value">{percent(model.metric?.precision_at_k)}</td><td>{model.metric ? `${model.metric.incident_found ?? '—'}/${model.metric.incident_total ?? '—'}` : '—'}</td><td>{percent(model.metric?.macro_recall)}</td><td><span className={model.score_available ? 'source-live' : 'source-pending'}>{model.score_available ? 'Score thật' : 'Chưa có'}</span></td><td><Status model={model}/></td><td><button className="benchmark-select" aria-label={`Xem ${model.name}`}><ChevronRight size={18}/></button></td></tr>)}</tbody></table></div><p className="benchmark-note"><Info size={15}/> Kết quả chỉ dùng để so sánh trên Development / CERT r4.2; không phải locked test hoặc kết luận production.</p></article>
      {selectedModel ? <aside className="detail-card"><div className="detail-header"><div><p className="eyebrow small">{selectedModel.family}</p><h2>{selectedModel.name}</h2></div><Status model={selectedModel}/></div><p className="detail-description">{selectedModel.description}</p><div className="signal-note"><Activity size={18}/><span><small>TÍN HIỆU CHÍNH</small><strong>{selectedModel.signal}</strong></span></div>{selectedModel.metric ? <div className="metric-grid"><Metric label={`Precision@${selectedModel.metric.k ?? 'K'}`} value={percent(selectedModel.metric.precision_at_k)}/><Metric label="Incident recall" value={percent(selectedModel.metric.incident_recall, 0)}/><Metric label="Macro recall" value={percent(selectedModel.metric.macro_recall)}/><Metric label="Top 5 user" value={percent(selectedModel.metric.top5_share)}/></div> : <div className="pending-box"><TimerReset size={20}/><div><strong>Chưa có artefact</strong><p>Hãy train {selectedModel.name} trước, sau đó dashboard sẽ đọc metric tự động.</p></div></div>}<div className="recommendation"><Info size={16}/><span>{selectedModel.recommendation}</span></div><button className="button primary full" disabled={!selectedModel.can_evaluate || Boolean(job && ['queued', 'running'].includes(job.status))} onClick={() => void evaluate()}>{job && job.model === selectedModel.id && ['queued', 'running'].includes(job.status) ? <><LoaderCircle size={17} className="spin"/> Đang đánh giá…</> : <><RefreshCw size={17}/> Đánh giá lại</>}</button>{job && job.model === selectedModel.id ? <p className={`job-result ${job.status}`}>{job.status === 'success' ? 'Đánh giá hoàn tất — metric đã được làm mới.' : job.status === 'error' ? job.error : 'Job đang chạy…'}</p> : null}</aside> : null}</div>
    <article className="panel comparison-panel"><div className="panel-title"><div><p className="eyebrow small"><BarChart3 size={14}/> So sánh có dữ liệu</p><h2>Hiệu quả phát hiện trên development</h2></div><span className="metric-note">Cùng P@K · higher is better</span></div><div className="compare-chart">{comparable.length ? <ResponsiveContainer width="100%" height="100%"><BarChart data={comparable} layout="vertical" margin={{ left: 14 }}><CartesianGrid horizontal={false} stroke="#E2E8F0"/><XAxis type="number" tickFormatter={value => `${value}%`} axisLine={false} tickLine={false}/><YAxis type="category" dataKey="name" width={96} axisLine={false} tickLine={false}/><Tooltip formatter={value => value == null ? '—' : `${value}%`}/><Bar dataKey="precision" name="Precision@K" fill="#6366F1" radius={[0, 6, 6, 0]}/><Bar dataKey="recall" name="Incident recall" fill="#10B981" radius={[0, 6, 6, 0]}/></BarChart></ResponsiveContainer> : <EmptyChart text="Chưa có metric để so sánh."/>}</div></article>
  </section>
}
function Metric({ label, value }: { label: string; value: string }) { return <div className="metric"><small>{label}</small><strong>{value}</strong></div> }

function AlertsPage({ models }: { models: Algorithm[] }) {
  const alertModels = models.filter(model => model.score_available)
  const [model, setModel] = useState('lstm_vae')
  const [userQuery, setUserQuery] = useState('')
  const [severity, setSeverity] = useState('')
  const [page, setPage] = useState(1)
  const [data, setData] = useState<{ items: Alert[]; total: number; page: number; page_size: number } | null>(null)
  const [selected, setSelected] = useState<AlertDetail | null>(null)
  const [error, setError] = useState<string | null>(null)
  useEffect(() => { if (!alertModels.some(item => item.id === model) && alertModels[0]) setModel(alertModels[0].id) }, [alertModels, model])
  useEffect(() => { if (!model) return; api.alerts({ model, page, page_size: 12, user_query: userQuery || undefined, severity: severity || undefined }).then(next => { setData(next); setError(null) }).catch(err => setError(err instanceof Error ? err.message : 'Không thể tải cảnh báo.')) }, [model, page, userQuery, severity])
  const open = (alert: Alert) => api.alert(alert.id).then(setSelected).catch(err => setError(err instanceof Error ? err.message : 'Không thể tải chi tiết.'))
  return <section className="page-section"><div className="page-intro compact"><p className="eyebrow"><ShieldAlert size={15} /> Analyst workspace</p><h1>Cảnh báo có <em>ngữ cảnh.</em></h1><p>Top-K score được chọn để analyst xem các user-ngày lệch chuẩn trước tiên.</p></div><div className="alerts-layout"><div><article className="filter-bar"><div className="filter-search"><Search size={18}/><input value={userQuery} onChange={event => { setPage(1); setUserQuery(event.target.value) }} placeholder="Tìm user CERT…" /></div><label><Filter size={16}/><select value={model} onChange={event => { setPage(1); setModel(event.target.value) }}>{alertModels.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}</select></label><label><select value={severity} onChange={event => { setPage(1); setSeverity(event.target.value) }}>{severityOptions.map(item => <option key={item} value={item}>{item || 'Mọi mức độ'}</option>)}</select></label></article>{error ? <div className="inline-error">{error}</div> : null}<article className="panel alert-table-panel"><div className="table-heading"><div><h2>Danh sách cảnh báo</h2><span>{data?.total?.toLocaleString('vi-VN') ?? '…'} alert trong budget</span></div><span className="env-chip"><Database size={14}/> Score thật</span></div><div className="table-scroll"><table><thead><tr><th>User</th><th>Ngày</th><th>Model</th><th>Score</th><th>Mức độ</th><th /></tr></thead><tbody>{data?.items.map(alert => <tr key={alert.id}><td><span className="user-cell"><UserRound size={15}/>{alert.user}</span></td><td>{dateText(alert.day)}</td><td>{models.find(item => item.id === alert.model)?.name ?? alert.model}</td><td><span className="score-cell"><i style={{ width: `${Math.max(8, alert.score_norm * 100)}%` }}/>{scoreText(alert.score_norm)}</span></td><td><span className={`severity ${alert.severity.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(' ', '-')}`}>{alert.severity}</span></td><td><button className="row-action" onClick={() => void open(alert)} aria-label={`Xem ${alert.user}`}><ChevronRight size={18}/></button></td></tr>)}{!data?.items.length ? <tr><td colSpan={6}><div className="no-alerts">Không có alert khớp bộ lọc.</div></td></tr> : null}</tbody></table></div><div className="pagination"><span>Trang {data?.page ?? 1}</span><div><button disabled={(data?.page ?? 1) <= 1} onClick={() => setPage(value => Math.max(1, value - 1))}>Trước</button><button disabled={(data?.items.length ?? 0) < 12} onClick={() => setPage(value => value + 1)}>Sau</button></div></div></article></div><AlertPanel detail={selected} onClose={() => setSelected(null)} /></div></section>
}

function AlertPanel({ detail, onClose }: { detail: AlertDetail | null; onClose: () => void }) { return <aside className="alert-detail"><div className="detail-header"><div><p className="eyebrow small">Chi tiết alert</p><h2>{detail ? detail.user : 'Chọn một alert'}</h2></div>{detail ? <button className="icon-button" onClick={onClose} aria-label="Đóng chi tiết"><X size={18}/></button> : null}</div>{detail ? <><div className="detail-risk"><div className="large-score">{scoreText(detail.score_norm)}<small>/100</small></div><div><span className={`severity ${detail.severity.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().replace(' ', '-')}`}>{detail.severity}</span><p>{detail.model_name}</p><small>{dateText(detail.day)}</small></div></div><h3>Dấu hiệu lệch chuẩn</h3><div className="deviation-list">{detail.top_deviations.map(item => <div key={item.feature}><div><strong>{item.feature}</strong><small>Giá trị {item.value.toLocaleString('vi-VN')} · median {item.median.toLocaleString('vi-VN')}</small></div><span className={item.deviation >= 0 ? 'positive' : 'negative'}>{item.deviation >= 0 ? '+' : ''}{item.deviation.toFixed(1)} IQR</span></div>)}</div><p className="detail-disclaimer"><Info size={15}/>{detail.note}</p></> : <div className="empty-detail"><ShieldAlert size={32}/><p>Chọn một dòng để xem score và feature lệch chuẩn nhất.</p></div>}</aside> }

function DataSourcesSection() {
  const [sources, setSources] = useState<DataSource[]>([])
  const [error, setError] = useState<string | null>(null)
  useEffect(() => {
    api.dataSources().then(setSources).catch(err => setError(err instanceof Error ? err.message : 'Không thể tải danh mục nguồn dữ liệu.'))
  }, [])
  return <section className="panel data-sources-panel">
    <div className="panel-title">
      <div><p className="eyebrow small"><Database size={14}/> Bảy nhóm dữ liệu đầu vào</p><h2>Nguồn CERT r4.2 trong pipeline cũ</h2></div>
      <span className="metric-note">Nguồn dữ liệu ≠ thuật toán</span>
    </div>
    <p className="data-sources-intro">Bảy nhóm dưới đây được liệt kê trong pipeline build CERT hiện có. Năm nguồn hành vi tạo tín hiệu trực tiếp; LDAP và Psychometric bổ sung ngữ cảnh nghiên cứu.</p>
    {error ? <p className="inline-error">{error}</p> : <div className="source-table-scroll"><table className="source-table"><thead><tr><th>Nguồn</th><th>Tệp thô</th><th>Vai trò trong UEBA</th><th>Quy mô</th><th>Artefact local</th></tr></thead><tbody>{sources.map(source => <tr key={source.id}><td><strong>{source.name}</strong><span>{source.description}</span></td><td><code>{source.raw_label}</code></td><td>{source.usage}</td><td>{source.rows ? `${source.rows.toLocaleString('vi-VN')} dòng` : '—'}{source.size_mb != null ? <small>{source.size_mb.toLocaleString('vi-VN')} MB</small> : null}</td><td><div className="source-state"><span className={source.raw_available ? 'source-live' : 'source-pending'}>{source.raw_available ? 'Raw có sẵn' : 'Thiếu raw'}</span><span className={source.parquet_available ? 'source-live' : 'source-pending'}>{source.parquet_available ? 'Parquet có sẵn' : 'Chưa có parquet'}</span></div></td></tr>)}</tbody></table></div>}
  </section>
}

function ProcessPage() {
  const stages = [
    { icon: <Database/>, title: 'Bảy nguồn CERT', text: 'Logon, device, file, email, HTTP, LDAP và psychometric được quản lý thành các nhóm đầu vào riêng.' },
    { icon: <Layers3/>, title: 'Feature engineering', text: 'Tạo baseline persona, xu hướng, mùa vụ và liên kết ngữ cảnh theo user-ngày.' },
    { icon: <Bot/>, title: 'Các detector', text: 'Mỗi thuật toán nhìn bất thường theo một giả định khác nhau.' },
    { icon: <ShieldAlert/>, title: 'Xếp hạng alert', text: 'Score cao được đưa vào alert budget để analyst ưu tiên kiểm tra.' },
    { icon: <UserRound/>, title: 'Analyst triage', text: 'Con người xem ngữ cảnh, không xem score như một kết luận tự động.' },
  ]
  return <section className="page-section"><div className="process-flow">{stages.map((stage, index) => <div className="process-stage" key={stage.title}><span className="process-icon">{stage.icon}</span><small>GIAI ĐOẠN 0{index + 1}</small><h2>{stage.title}</h2><p>{stage.text}</p>{index < stages.length - 1 ? <span className="flow-arrow"><ArrowRight size={20}/></span> : null}</div>)}</div><DataSourcesSection /><section className="guardrails"><div><p className="eyebrow small"><Info size={14}/> Điều cần nhớ</p><h2>Phát hiện bất thường không đồng nghĩa với kết luận vi phạm.</h2></div><ul><li><CheckCircle2/> Metric là kết quả có nhãn trên development CERT r4.2.</li><li><CheckCircle2/> OCSVM và VGAE chỉ xuất hiện số liệu sau khi train/evaluate.</li><li><CheckCircle2/> Trước production cần locked test, hiệu chỉnh ngưỡng và quy trình analyst.</li></ul></section></section>
}

export default App
