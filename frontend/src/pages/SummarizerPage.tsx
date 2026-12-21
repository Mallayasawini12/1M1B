import { useCallback, useEffect, useState } from 'react'
import {
  Check,
  Copy,
  Download,
  FileText,
  Loader2,
  Sparkles,
  Trash2,
} from 'lucide-react'
import { api } from '../lib/api'
import { useToast } from '../context/ToastContext'
import { downloadPdfFile, formatRelativeTime } from '../lib/utils'
import type { StudyDocument, SummaryItem } from '../types'
import { Badge } from '../components/ui/Badge'
import { EmptyState } from '../components/ui/EmptyState'

export function SummarizerPage() {
  const { showToast } = useToast()
  const [documents, setDocuments] = useState<StudyDocument[]>([])
  const [summaries, setSummaries] = useState<SummaryItem[]>([])
  const [selectedDocIds, setSelectedDocIds] = useState<number[]>([])
  const [mode, setMode] = useState<'short' | 'detailed'>('detailed')
  const [activeSummary, setActiveSummary] = useState<SummaryItem | null>(null)

  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [copied, setCopied] = useState(false)

  const loadData = useCallback(async () => {
    try {
      const [docs, sums] = await Promise.all([api.listDocuments(), api.listSummaries()])
      const readyDocs = docs.filter((d) => d.status === 'ready')
      setDocuments(readyDocs)
      setSummaries(sums)
      if (readyDocs.length > 0 && selectedDocIds.length === 0) {
        setSelectedDocIds([readyDocs[0].id])
      }
      if (sums.length > 0 && !activeSummary) {
        setActiveSummary(sums[0])
      }
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load summarizer', 'error')
    } finally {
      setLoading(false)
    }
  }, [showToast, selectedDocIds.length, activeSummary])

  useEffect(() => {
    loadData()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const toggleDoc = (id: number) => {
    setSelectedDocIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]))
  }

  const handleGenerate = async () => {
    if (selectedDocIds.length === 0) {
      showToast('Please select at least one document to summarize.', 'error')
      return
    }
    setGenerating(true)
    try {
      const created = await api.generateSummary(selectedDocIds, mode)
      setSummaries((prev) => [created, ...prev])
      setActiveSummary(created)
      showToast(`${mode === 'detailed' ? 'Detailed' : 'Short'} summary generated!`)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to generate summary', 'error')
    } finally {
      setGenerating(false)
    }
  }

  const handleDelete = async (id: number) => {
    try {
      await api.deleteSummary(id)
      const next = summaries.filter((s) => s.id !== id)
      setSummaries(next)
      if (activeSummary?.id === id) setActiveSummary(next[0] || null)
      showToast('Summary deleted')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to delete summary', 'error')
    }
  }

  const handleCopy = async () => {
    if (!activeSummary) return
    await navigator.clipboard.writeText(activeSummary.markdown_text)
    setCopied(true)
    showToast('Summary copied as Markdown')
    setTimeout(() => setCopied(false), 2000)
  }

  const handleDownload = () => {
    if (!activeSummary) return
    const safeName = activeSummary.title.replace(/[^a-zA-Z0-9_-]+/g, '_')
    downloadPdfFile(
      `${safeName}_${activeSummary.mode}_summary.pdf`,
      activeSummary.title,
      activeSummary.markdown_text,
      `Sources: ${activeSummary.document_names} • Mode: ${activeSummary.mode}`,
    )
    showToast('Summary downloaded as PDF')
  }

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-royal-600" />
      </div>
    )
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-navy-900">Smart Summarizer</h2>
        <p className="mt-1 text-sm text-slate-500">
          Select one or more study documents to generate concise revision notes or comprehensive detailed summaries with headings and bullet points.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Controls Column */}
        <div className="space-y-5 lg:col-span-4">
          <div className="surface-card p-5">
            <h3 className="text-sm font-semibold text-navy-900">1. Select Documents</h3>
            <div className="mt-3 max-h-56 space-y-1.5 overflow-y-auto">
              {documents.length === 0 ? (
                <p className="text-xs text-slate-500">No indexed documents available yet.</p>
              ) : (
                documents.map((doc) => {
                  const checked = selectedDocIds.includes(doc.id)
                  return (
                    <label
                      key={doc.id}
                      className={`flex cursor-pointer items-center gap-2.5 rounded-lg border px-3 py-2 text-xs transition-colors ${
                        checked
                          ? 'border-royal-300 bg-royal-50/70 text-navy-900'
                          : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                      }`}
                    >
                      <input
                        type="checkbox"
                        checked={checked}
                        onChange={() => toggleDoc(doc.id)}
                        className="h-3.5 w-3.5 rounded border-slate-300 text-royal-600 focus:ring-royal-500"
                      />
                      <div className="min-w-0 flex-1">
                        <p className="truncate font-medium">{doc.filename}</p>
                        <p className="text-[11px] text-slate-400">{doc.page_count} pages · {doc.subject}</p>
                      </div>
                    </label>
                  )
                })
              )}
            </div>

            <h3 className="mt-5 text-sm font-semibold text-navy-900">2. Summary Depth</h3>
            <div className="mt-2.5 grid grid-cols-2 gap-2">
              {(['short', 'detailed'] as const).map((m) => (
                <button
                  key={m}
                  onClick={() => setMode(m)}
                  className={`rounded-lg border px-3 py-2.5 text-left transition-all ${
                    mode === m
                      ? 'border-royal-600 bg-royal-50 text-navy-900 ring-1 ring-royal-600/20'
                      : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  <p className="text-xs font-semibold capitalize">{m}</p>
                  <p className="mt-0.5 text-[10px] text-slate-500">
                    {m === 'short' ? 'Quick revision brief' : 'Full headings & bullets'}
                  </p>
                </button>
              ))}
            </div>

            <button
              onClick={handleGenerate}
              disabled={generating || selectedDocIds.length === 0}
              className="btn-primary mt-5 w-full"
            >
              {generating ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Generating Summary...
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  Generate Summary
                </>
              )}
            </button>
          </div>

          {/* Saved Summaries History */}
          <div className="surface-card p-5">
            <h3 className="mb-3 text-sm font-semibold text-navy-900">Saved Summaries</h3>
            {summaries.length === 0 ? (
              <p className="text-xs text-slate-400">Generated summaries will appear here.</p>
            ) : (
              <div className="max-h-64 space-y-2 overflow-y-auto">
                {summaries.map((s) => (
                  <div
                    key={s.id}
                    onClick={() => setActiveSummary(s)}
                    className={`group flex cursor-pointer items-center justify-between rounded-lg border p-2.5 transition-colors ${
                      activeSummary?.id === s.id
                        ? 'border-royal-300 bg-royal-50/70'
                        : 'border-slate-200 bg-white hover:bg-slate-50'
                    }`}
                  >
                    <div className="min-w-0 pr-2">
                      <p className="truncate text-xs font-semibold text-navy-900">{s.title}</p>
                      <p className="mt-0.5 text-[11px] capitalize text-slate-500">
                        {s.mode} · {formatRelativeTime(s.created_at)}
                      </p>
                    </div>
                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                        handleDelete(s.id)
                      }}
                      className="text-slate-400 hover:text-red-600"
                      title="Delete summary"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Summary Output Column */}
        <div className="lg:col-span-8">
          {!activeSummary ? (
            <EmptyState
              icon={<FileText className="h-6 w-6" />}
              title="No summary selected"
              description="Choose one or more uploaded documents on the left, select Short or Detailed depth, and generate a structured summary."
            />
          ) : (
            <div className="surface-card overflow-hidden">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 bg-slate-50/60 px-6 py-4">
                <div className="min-w-0">
                  <div className="flex items-center gap-2">
                    <h3 className="truncate text-base font-bold text-navy-900">{activeSummary.title}</h3>
                    <Badge variant="blue" className="capitalize">
                      {activeSummary.mode}
                    </Badge>
                  </div>
                  <p className="mt-0.5 text-xs text-slate-500">
                    Sources: {activeSummary.document_names}
                  </p>
                </div>

                <div className="flex items-center gap-2">
                  <button onClick={handleCopy} className="btn-secondary px-3 py-1.5 text-xs">
                    {copied ? <Check className="h-3.5 w-3.5 text-emerald-600" /> : <Copy className="h-3.5 w-3.5" />}
                    {copied ? 'Copied' : 'Copy'}
                  </button>
                  <button onClick={handleDownload} className="btn-navy px-3 py-1.5 text-xs">
                    <Download className="h-3.5 w-3.5" />
                    Download PDF
                  </button>
                </div>
              </div>

              <div className="space-y-6 p-6">
                {/* Overview */}
                <div>
                  <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-royal-600">
                    Executive Overview
                  </h4>
                  <p className="rounded-xl border border-slate-100 bg-slate-50/70 p-4 text-sm leading-relaxed text-slate-700">
                    {activeSummary.overview}
                  </p>
                </div>

                {/* Key Takeaways */}
                {activeSummary.key_takeaways.length > 0 && (
                  <div>
                    <h4 className="mb-2.5 text-xs font-semibold uppercase tracking-wider text-royal-600">
                      Key Takeaways
                    </h4>
                    <ul className="space-y-2">
                      {activeSummary.key_takeaways.map((item, idx) => (
                        <li
                          key={idx}
                          className="flex items-start gap-2.5 text-sm leading-relaxed text-slate-700"
                        >
                          <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-royal-600" />
                          <span>{item}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                )}

                {/* Sections */}
                <div className="space-y-4">
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-royal-600">
                    Structured Breakdown
                  </h4>
                  {activeSummary.sections.map((sec, idx) => (
                    <div key={idx} className="rounded-xl border border-slate-200 bg-white p-4">
                      <div className="mb-2.5 flex items-center justify-between gap-2">
                        <h5 className="text-sm font-semibold text-navy-900">{sec.heading}</h5>
                        {sec.page_reference && <Badge variant="slate">{sec.page_reference}</Badge>}
                      </div>
                      <ul className="space-y-1.5">
                        {sec.bullets.map((b, bi) => (
                          <li key={bi} className="flex items-start gap-2 text-sm leading-relaxed text-slate-700">
                            <span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-slate-300" />
                            <span>{b}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
