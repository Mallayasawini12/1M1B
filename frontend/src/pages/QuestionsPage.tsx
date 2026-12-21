import { useCallback, useEffect, useState } from 'react'
import {
  ChevronDown,
  ChevronUp,
  Download,
  HelpCircle,
  Loader2,
  Sparkles,
  Trash2,
} from 'lucide-react'
import { api } from '../lib/api'
import { useToast } from '../context/ToastContext'
import { downloadTextFile, formatRelativeTime } from '../lib/utils'
import type { QuestionBank, StudyDocument } from '../types'
import { Badge } from '../components/ui/Badge'
import { EmptyState } from '../components/ui/EmptyState'

export function QuestionsPage() {
  const { showToast } = useToast()
  const [documents, setDocuments] = useState<StudyDocument[]>([])
  const [banks, setBanks] = useState<QuestionBank[]>([])
  const [activeBank, setActiveBank] = useState<QuestionBank | null>(null)

  const [docId, setDocId] = useState<number>(0)
  const [c2, setC2] = useState(4)
  const [c5, setC5] = useState(3)
  const [c10, setC10] = useState(2)
  const [difficulty, setDifficulty] = useState('mixed')

  const [markFilter, setMarkFilter] = useState<number | 'all'>('all')
  const [diffFilter, setDiffFilter] = useState('all')
  const [expandedIds, setExpandedIds] = useState<Set<string>>(new Set())

  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)

  const loadData = useCallback(async () => {
    try {
      const [docs, qbanks] = await Promise.all([api.listDocuments(), api.listQuestionBanks()])
      const ready = docs.filter((d) => d.status === 'ready')
      setDocuments(ready)
      setBanks(qbanks)
      if (ready.length > 0) setDocId(ready[0].id)
      if (qbanks.length > 0) setActiveBank(qbanks[0])
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load question generator', 'error')
    } finally {
      setLoading(false)
    }
  }, [showToast])

  useEffect(() => {
    loadData()
  }, [loadData])

  const handleGenerate = async () => {
    if (!docId) {
      showToast('Select a document first.', 'error')
      return
    }
    if (c2 + c5 + c10 === 0) {
      showToast('Request at least one question.', 'error')
      return
    }
    setGenerating(true)
    try {
      const bank = await api.generateQuestions({
        document_id: docId,
        count_2_mark: c2,
        count_5_mark: c5,
        count_10_mark: c10,
        difficulty,
      })
      setBanks((prev) => [bank, ...prev])
      setActiveBank(bank)
      setMarkFilter('all')
      setDiffFilter('all')
      setExpandedIds(new Set())
      showToast(`Generated ${bank.total_questions} exam questions!`)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Generation failed', 'error')
    } finally {
      setGenerating(false)
    }
  }

  const toggleExpand = (id: string) => {
    setExpandedIds((prev) => {
      const next = new Set(prev)
      if (next.has(id)) next.delete(id)
      else next.add(id)
      return next
    })
  }

  const handleDeleteBank = async (id: number) => {
    try {
      await api.deleteQuestionBank(id)
      const next = banks.filter((b) => b.id !== id)
      setBanks(next)
      if (activeBank?.id === id) setActiveBank(next[0] || null)
      showToast('Question bank deleted')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed', 'error')
    }
  }

  const exportQuestions = () => {
    if (!activeBank) return
    const lines = [`# ${activeBank.title}`, '']
    ;[2, 5, 10].forEach((m) => {
      const group = activeBank.questions.filter((q) => q.marks === m)
      if (group.length > 0) {
        lines.push(`## ${m}-Mark Questions`, '')
        group.forEach((q, idx) => {
          lines.push(`${idx + 1}. **${q.question}** *(${q.topic} · ${q.difficulty} · ${q.page_reference})*`)
          lines.push(`   - Answer Outline: ${q.answer_outline}`, '')
        })
      }
    })
    downloadTextFile(`${activeBank.document_name}_exam_questions.md`, lines.join('\n'))
    showToast('Question paper exported')
  }

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-royal-600" />
      </div>
    )
  }

  const filteredQuestions = (activeBank?.questions || []).filter((q) => {
    if (markFilter !== 'all' && q.marks !== markFilter) return false
    if (diffFilter !== 'all' && q.difficulty.toLowerCase() !== diffFilter) return false
    return true
  })

  const diffBadge = (d: string) => {
    const dl = d.toLowerCase()
    if (dl === 'easy') return <Badge variant="green">Easy</Badge>
    if (dl === 'hard') return <Badge variant="red">Hard</Badge>
    return <Badge variant="amber">Medium</Badge>
  }

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-navy-900">Important Question Generator</h2>
        <p className="mt-1 text-sm text-slate-500">
          Generate university-style 2-mark, 5-mark, and 10-mark exam questions organized by topic, difficulty, and grounded answer outlines.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Config Panel */}
        <div className="space-y-5 lg:col-span-4">
          <div className="surface-card space-y-4 p-5">
            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-700">Source Document</label>
              <select
                value={docId}
                onChange={(e) => setDocId(Number(e.target.value))}
                className="input-field"
              >
                {documents.length === 0 && <option value={0}>No documents uploaded</option>}
                {documents.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.filename}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-3 gap-2.5">
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-slate-600">2-Mark</label>
                <input
                  type="number"
                  min={0}
                  max={12}
                  value={c2}
                  onChange={(e) => setC2(Number(e.target.value))}
                  className="input-field px-2.5 py-2 text-center"
                />
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-slate-600">5-Mark</label>
                <input
                  type="number"
                  min={0}
                  max={10}
                  value={c5}
                  onChange={(e) => setC5(Number(e.target.value))}
                  className="input-field px-2.5 py-2 text-center"
                />
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-slate-600">10-Mark</label>
                <input
                  type="number"
                  min={0}
                  max={8}
                  value={c10}
                  onChange={(e) => setC10(Number(e.target.value))}
                  className="input-field px-2.5 py-2 text-center"
                />
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-700">Difficulty Level</label>
              <select
                value={difficulty}
                onChange={(e) => setDifficulty(e.target.value)}
                className="input-field"
              >
                <option value="mixed">Mixed (Recommended for Exams)</option>
                <option value="easy">Easy (Recall &amp; Definitions)</option>
                <option value="medium">Medium (Conceptual &amp; Applied)</option>
                <option value="hard">Hard (Analytical &amp; Synthesis)</option>
              </select>
            </div>

            <button
              onClick={handleGenerate}
              disabled={generating || !docId}
              className="btn-primary w-full"
            >
              {generating ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Generating Questions...
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  Generate Question Bank
                </>
              )}
            </button>
          </div>

          <div className="surface-card p-5">
            <h3 className="mb-3 text-sm font-semibold text-navy-900">Saved Question Banks</h3>
            {banks.length === 0 ? (
              <p className="text-xs text-slate-400">Generated banks appear here.</p>
            ) : (
              <div className="max-h-60 space-y-2 overflow-y-auto">
                {banks.map((b) => (
                  <div
                    key={b.id}
                    onClick={() => {
                      setActiveBank(b)
                      setMarkFilter('all')
                      setDiffFilter('all')
                      setExpandedIds(new Set())
                    }}
                    className={`flex cursor-pointer items-center justify-between rounded-lg border p-2.5 transition-colors ${
                      activeBank?.id === b.id
                        ? 'border-royal-300 bg-royal-50/70'
                        : 'border-slate-200 bg-white hover:bg-slate-50'
                    }`}
                  >
                    <div className="min-w-0 pr-2">
                      <p className="truncate text-xs font-semibold text-navy-900">{b.document_name}</p>
                      <p className="text-[11px] text-slate-500">
                        {b.total_questions} Qs · {formatRelativeTime(b.created_at)}
                      </p>
                    </div>
                    <button
                      onClick={(e) => {
                        e.stopPropagation()
                        handleDeleteBank(b.id)
                      }}
                      className="text-slate-400 hover:text-red-600"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Questions Output */}
        <div className="space-y-4 lg:col-span-8">
          {!activeBank ? (
            <EmptyState
              icon={<HelpCircle className="h-6 w-6" />}
              title="No question bank generated yet"
              description="Choose a document and configure your desired 2-mark, 5-mark, and 10-mark question counts to generate a structured exam bank."
            />
          ) : (
            <>
              <div className="surface-card flex flex-wrap items-center justify-between gap-3 p-4">
                <div className="flex flex-wrap items-center gap-2">
                  {(['all', 2, 5, 10] as const).map((m) => (
                    <button
                      key={String(m)}
                      onClick={() => setMarkFilter(m)}
                      className={`rounded-lg border px-3 py-1.5 text-xs font-semibold transition-colors ${
                        markFilter === m
                          ? 'border-navy-900 bg-navy-900 text-white'
                          : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                      }`}
                    >
                      {m === 'all' ? 'All Marks' : `${m} Marks`}
                    </button>
                  ))}
                  <select
                    value={diffFilter}
                    onChange={(e) => setDiffFilter(e.target.value)}
                    className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700"
                  >
                    <option value="all">All Difficulty</option>
                    <option value="easy">Easy</option>
                    <option value="medium">Medium</option>
                    <option value="hard">Hard</option>
                  </select>
                </div>

                <div className="flex items-center gap-3">
                  <span className="text-xs text-slate-500">
                    Showing <strong className="text-navy-900">{filteredQuestions.length}</strong> of {activeBank.questions.length}
                  </span>
                  <button onClick={exportQuestions} className="btn-secondary px-3 py-1.5 text-xs">
                    <Download className="h-3.5 w-3.5" />
                    Export .md
                  </button>
                </div>
              </div>

              {filteredQuestions.length === 0 ? (
                <EmptyState
                  icon={<HelpCircle className="h-6 w-6" />}
                  title="No questions match the current filter"
                  description={`This bank has ${activeBank.questions.length} question(s), none matching "${markFilter === 'all' ? 'All Marks' : `${markFilter} Marks`}" and "${diffFilter}" difficulty.`}
                  action={
                    <button
                      onClick={() => {
                        setMarkFilter('all')
                        setDiffFilter('all')
                      }}
                      className="btn-primary px-4 py-2 text-xs"
                    >
                      Show All {activeBank.questions.length} Questions
                    </button>
                  }
                />
              ) : (
              <div className="space-y-3">
                {filteredQuestions.map((q, idx) => {
                  const open = expandedIds.has(q.id)
                  return (
                    <div key={q.id} className="surface-card p-5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <Badge variant="navy">{q.marks} Marks</Badge>
                          {diffBadge(q.difficulty)}
                          <Badge variant="slate">{q.topic}</Badge>
                        </div>
                        <span className="text-xs font-medium text-slate-400">{q.page_reference}</span>
                      </div>

                      <p className="mt-3 text-sm font-medium leading-relaxed text-navy-900">
                        {idx + 1}. {q.question}
                      </p>

                      <button
                        onClick={() => toggleExpand(q.id)}
                        className="mt-3 inline-flex items-center gap-1 text-xs font-semibold text-royal-600 hover:text-royal-700"
                      >
                        {open ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                        {open ? 'Hide answer outline' : 'View answer outline'}
                      </button>

                      {open && (
                        <div className="mt-2.5 rounded-lg border border-royal-100 bg-royal-50/50 p-3.5 text-xs leading-relaxed text-slate-700">
                          {q.answer_outline}
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  )
}
