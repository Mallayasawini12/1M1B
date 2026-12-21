import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ArrowRight,
  BookOpenCheck,
  BrainCircuit,
  Briefcase,
  Clock,
  FileText,
  FolderOpen,
  HelpCircle,
  Loader2,
  MessageSquareText,
  Sparkles,
  Upload,
} from 'lucide-react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../lib/api'
import { useAuth } from '../context/AuthContext'
import { formatBytes, formatRelativeTime } from '../lib/utils'
import type { DashboardStats } from '../types'
import { Badge } from '../components/ui/Badge'
import { Modal } from '../components/ui/Modal'

const QUICK_TOOLS = [
  { to: '/documents', label: 'Upload Documents', desc: 'PDF, PPT, PPTX, DOCX, TXT', icon: Upload, color: 'bg-royal-50 text-royal-600' },
  { to: '/chat', label: 'AI Chat Assistant', desc: 'Cited RAG answers', icon: MessageSquareText, color: 'bg-navy-50 text-navy-800' },
  { to: '/summarizer', label: 'Smart Summarizer', desc: 'Short & detailed notes', icon: FileText, color: 'bg-emerald-50 text-emerald-700' },
  { to: '/questions', label: 'Question Generator', desc: '2, 5 & 10-mark banks', icon: HelpCircle, color: 'bg-amber-50 text-amber-700' },
  { to: '/quiz', label: 'Quiz Generator', desc: 'Interactive MCQs', icon: BrainCircuit, color: 'bg-indigo-50 text-indigo-700' },
  { to: '/exam-prep', label: 'Exam Preparation', desc: 'Readiness & tasks', icon: BookOpenCheck, color: 'bg-sky-50 text-sky-700' },
  { to: '/placement', label: 'Placement Prep', desc: 'Aptitude, Tech & HR', icon: Briefcase, color: 'bg-teal-50 text-teal-700' },
]

const MODULE_META: Array<{ key: string; label: string; color: string }> = [
  { key: 'quiz', label: 'Quiz Generator', color: 'bg-indigo-600' },
  { key: 'summarizer', label: 'Summarizer', color: 'bg-emerald-600' },
  { key: 'chat', label: 'AI Chat Assistant', color: 'bg-royal-600' },
  { key: 'questions', label: 'Question Generator', color: 'bg-amber-500' },
  { key: 'exam_prep', label: 'Exam Preparation', color: 'bg-sky-600' },
  { key: 'placement', label: 'Placement Prep', color: 'bg-teal-600' },
  { key: 'documents', label: 'Documents', color: 'bg-navy-800' },
]

function formatStudyDuration(totalSeconds: number): string {
  const s = Math.max(0, Math.floor(totalSeconds))
  const hours = Math.floor(s / 3600)
  const mins = Math.floor((s % 3600) / 60)
  const secs = s % 60
  return `${hours}h ${String(mins).padStart(2, '0')}m ${String(secs).padStart(2, '0')}s`
}

export function DashboardPage() {
  const { user } = useAuth()
  const [stats, setStats] = useState<DashboardStats | null>(null)
  const [liveSeconds, setLiveSeconds] = useState<number>(0)
  const [timeModalOpen, setTimeModalOpen] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    api
      .getDashboardStats()
      .then((data) => {
        if (active) {
          setStats(data)
          setLiveSeconds(data.study_time_seconds || 0)
        }
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : 'Failed to load dashboard')
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  // Smooth live counter while actively viewing the dashboard
  useEffect(() => {
    if (!stats) return
    const timer = setInterval(() => {
      if (document.visibilityState === 'visible') {
        setLiveSeconds((prev) => prev + 1)
      }
    }, 1000)
    return () => clearInterval(timer)
  }, [stats])

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-royal-600" />
      </div>
    )
  }

  if (error || !stats) {
    return (
      <div className="rounded-xl border border-red-200 bg-red-50 p-6 text-sm text-red-700">
        {error || 'Unable to load dashboard data.'}
      </div>
    )
  }

  const firstName = user?.full_name?.split(' ')[0] || 'Student'

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="surface-card flex flex-col justify-between gap-4 bg-white p-6 sm:flex-row sm:items-center">
        <div>
          <div className="mb-1 inline-flex items-center gap-1.5 text-xs font-semibold text-royal-600">
            <Sparkles className="h-3.5 w-3.5" />
            Smart Learning Workspace
          </div>
          <h2 className="text-2xl font-bold tracking-tight text-navy-900">
            Welcome back, {firstName}
          </h2>
          <p className="mt-1 text-sm text-slate-500">
            {user?.major} · {stats.document_count} indexed document{stats.document_count === 1 ? '' : 's'} · {stats.total_pages} pages ready for AI study.
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Link to="/documents" className="btn-secondary">
            <Upload className="h-4 w-4" />
            Upload Notes
          </Link>
          <Link to="/chat" className="btn-primary">
            <MessageSquareText className="h-4 w-4" />
            Ask AI Assistant
          </Link>
        </div>
      </div>

      {/* KPI Grid */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="surface-card p-5">
          <div className="flex items-center justify-between">
            <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Uploaded Documents</p>
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-royal-50 text-royal-600">
              <FolderOpen className="h-4 w-4" />
            </div>
          </div>
          <p className="mt-3 text-3xl font-bold text-navy-900">{stats.document_count}</p>
          <p className="mt-1 text-xs text-slate-500">{stats.total_pages} pages indexed in FAISS</p>
        </div>

        <button
          type="button"
          onClick={() => setTimeModalOpen(true)}
          className="surface-card group p-5 text-left transition-all hover:border-royal-300 hover:shadow-cardHover focus:outline-none focus:ring-2 focus:ring-royal-500/20"
        >
          <div className="flex items-center justify-between">
            <p className="text-xs font-medium uppercase tracking-wide text-slate-500 group-hover:text-royal-700">
              Activity Time
            </p>
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-navy-50 text-navy-800 transition-colors group-hover:bg-royal-600 group-hover:text-white">
              <Clock className="h-4 w-4" />
            </div>
          </div>
          {(() => {
            const byMod = stats.study_time_by_module || {}
            const totalModSecs = Object.values(byMod).reduce((s, v) => s + (v || 0), 0)
            const topEntry = MODULE_META.map((m) => ({ ...m, secs: byMod[m.key] || 0 }))
              .sort((a, b) => b.secs - a.secs)[0]
            return (
              <>
                <p className="mt-3 whitespace-nowrap text-2xl font-bold tabular-nums text-navy-900 xl:text-3xl">
                  {formatStudyDuration(totalModSecs)}
                </p>
                <p className="mt-1 truncate text-xs text-royal-600 group-hover:underline">
                  {topEntry && topEntry.secs > 0
                    ? `Top: ${topEntry.label} · Click for breakdown`
                    : 'Click to view section timings'}
                </p>
              </>
            )
          })()}
        </button>

        <div className="surface-card p-5">
          <div className="flex items-center justify-between">
            <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Exam Questions</p>
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-50 text-amber-700">
              <HelpCircle className="h-4 w-4" />
            </div>
          </div>
          <p className="mt-3 text-3xl font-bold text-navy-900">{stats.question_count}</p>
          <p className="mt-1 text-xs text-slate-500">2, 5 &amp; 10-mark banks</p>
        </div>

        <div className="surface-card p-5">
          <div className="flex items-center justify-between">
            <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Avg. Quiz Score</p>
            <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700">
              <BrainCircuit className="h-4 w-4" />
            </div>
          </div>
          <p className="mt-3 text-3xl font-bold text-navy-900">
            {stats.quiz_count > 0 ? `${stats.avg_quiz_score}%` : '—'}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            {stats.quiz_count} completed quiz{stats.quiz_count === 1 ? '' : 'zes'}
          </p>
        </div>
      </div>

      {/* Quick Access Tools */}
      <div>
        <h3 className="mb-3 text-sm font-semibold text-navy-900">Quick-Access Tools</h3>
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {QUICK_TOOLS.map((tool) => {
            const Icon = tool.icon
            return (
              <Link
                key={tool.to}
                to={tool.to}
                className="surface-card group flex items-center justify-between p-4 transition-all hover:border-royal-200 hover:shadow-cardHover"
              >
                <div className="flex items-center gap-3.5">
                  <div className={`flex h-10 w-10 items-center justify-center rounded-lg ${tool.color}`}>
                    <Icon className="h-5 w-5" />
                  </div>
                  <div>
                    <p className="text-sm font-semibold text-navy-900">{tool.label}</p>
                    <p className="text-xs text-slate-500">{tool.desc}</p>
                  </div>
                </div>
                <ArrowRight className="h-4 w-4 text-slate-300 transition-transform group-hover:translate-x-0.5 group-hover:text-royal-600" />
              </Link>
            )
          })}
        </div>
      </div>

      {/* Hours Used Chart */}
      <div className="surface-card p-6">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h3 className="text-sm font-semibold text-navy-900">Hours Used (Last 7 Days)</h3>
            <p className="text-xs text-slate-500">Real study hours tracked each day across EduGuide AI</p>
          </div>
          <Badge variant="blue">Active Week</Badge>
        </div>
        <div className="h-60 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={stats.weekly_activity} margin={{ top: 8, right: 8, left: -12, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" vertical={false} />
              <XAxis dataKey="day" tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} />
              <YAxis
                tick={{ fontSize: 12, fill: '#64748B' }}
                axisLine={false}
                tickLine={false}
                tickFormatter={(v) => `${v}h`}
              />
              <Tooltip
                cursor={{ fill: '#F1F5F9' }}
                formatter={(value: number, _name: string, props: { payload?: { seconds?: number } }) => {
                  const secs = props?.payload?.seconds ?? Math.round(value * 3600)
                  return [`${Number(value).toFixed(2)} hrs (${formatStudyDuration(secs)})`, 'Hours Used']
                }}
                contentStyle={{
                  borderRadius: '10px',
                  border: '1px solid #E2E8F0',
                  boxShadow: '0 4px 16px rgba(11,23,48,0.08)',
                  fontSize: '12px',
                }}
              />
              <Bar dataKey="hours" name="Hours Used" fill="#2563EB" radius={[6, 6, 0, 0]} maxBarSize={42} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Recent Files */}
      <div className="surface-card overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-100 px-6 py-4">
          <h3 className="text-sm font-semibold text-navy-900">Recent Study Files</h3>
          <Link to="/documents" className="text-xs font-semibold text-royal-600 hover:text-royal-700">
            View all →
          </Link>
        </div>
        {stats.recent_documents.length === 0 ? (
          <div className="px-6 py-10 text-center text-sm text-slate-500">
            No documents uploaded yet.{' '}
            <Link to="/documents" className="font-semibold text-royal-600 hover:underline">
              Upload your first PDF, DOCX, or PPTX
            </Link>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-100 bg-slate-50/70 text-xs font-medium text-slate-500">
                <tr>
                  <th className="px-6 py-3">Document</th>
                  <th className="px-4 py-3">Subject</th>
                  <th className="px-4 py-3">Pages</th>
                  <th className="px-4 py-3">Size</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-6 py-3 text-right">Uploaded</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {stats.recent_documents.map((doc) => (
                  <tr key={doc.id} className="hover:bg-slate-50/60">
                    <td className="px-6 py-3.5">
                      <span className="font-medium text-navy-900">{doc.filename}</span>
                      {doc.status === 'error' && doc.error_message && (
                        <p className="mt-0.5 max-w-xs truncate text-[11px] text-red-600" title={doc.error_message}>
                          {doc.error_message}
                        </p>
                      )}
                    </td>
                    <td className="px-4 py-3.5 text-slate-600">{doc.subject}</td>
                    <td className="px-4 py-3.5 text-slate-600">{doc.page_count}</td>
                    <td className="px-4 py-3.5 text-slate-500">{formatBytes(doc.file_size)}</td>
                    <td className="px-4 py-3.5">
                      <Badge variant={doc.status === 'ready' ? 'green' : doc.status === 'error' ? 'red' : 'amber'}>
                        {doc.status === 'ready' ? 'Indexed' : doc.status === 'error' ? 'Needs Vision OCR' : doc.status}
                      </Badge>
                    </td>
                    <td className="px-6 py-3.5 text-right text-xs text-slate-400">
                      <span className="inline-flex items-center gap-1">
                        <Clock className="h-3 w-3" />
                        {formatRelativeTime(doc.uploaded_at)}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Activity Time Breakdown Modal */}
      <Modal
        open={timeModalOpen}
        onClose={() => setTimeModalOpen(false)}
        title="Activity Time Breakdown"
        subtitle="Exact time spent in each study section across EduGuide AI."
        maxWidth="max-w-lg"
      >
        {(() => {
          const byMod = stats.study_time_by_module || {}
          const rows = MODULE_META.map((m) => ({ ...m, secs: byMod[m.key] || 0 })).sort(
            (a, b) => b.secs - a.secs
          )
          const totalModSecs = rows.reduce((s, r) => s + r.secs, 0)
          return (
            <div className="space-y-5">
              <div className="flex items-center justify-between rounded-xl border border-royal-100 bg-royal-50/60 px-4 py-3.5">
                <div>
                  <p className="text-xs font-medium text-royal-700">Total Active Activity Time</p>
                  <p className="mt-0.5 text-2xl font-bold tabular-nums text-navy-900">
                    {formatStudyDuration(totalModSecs)}
                  </p>
                </div>
                <Clock className="h-6 w-6 text-royal-600" />
              </div>

              <div className="space-y-3.5">
                {rows.map((r) => {
                  const share = totalModSecs > 0 ? Math.round((r.secs / totalModSecs) * 100) : 0
                  return (
                    <div
                      key={r.key}
                      className="rounded-lg border border-slate-100 bg-slate-50/60 p-3"
                    >
                      <div className="mb-1.5 flex items-center justify-between text-sm">
                        <span className="font-semibold text-navy-900">{r.label}</span>
                        <div className="flex items-center gap-2">
                          <span className="text-xs text-slate-400">{share}%</span>
                          <span className="font-bold tabular-nums text-navy-900">
                            {formatStudyDuration(r.secs)}
                          </span>
                        </div>
                      </div>
                      <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200/70">
                        <div
                          className={`h-full rounded-full transition-all duration-300 ${r.color}`}
                          style={{ width: `${r.secs > 0 ? Math.max(3, share) : 0}%` }}
                        />
                      </div>
                    </div>
                  )
                })}
              </div>
            </div>
          )
        })()}
      </Modal>
    </div>
  )
}
