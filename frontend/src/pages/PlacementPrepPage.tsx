import React, { useCallback, useEffect, useState } from 'react'
import {
  Award,
  Briefcase,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Circle,
  Code2,
  FileSearch,
  Loader2,
  MessageSquare,
  Plus,
  RotateCcw,
  Save,
  Search,
  Sparkles,
  Target,
  Trash2,
  XCircle,
} from 'lucide-react'
import { api } from '../lib/api'
import { useToast } from '../context/ToastContext'
import { formatRelativeTime } from '../lib/utils'
import type {
  AptitudeQuestion,
  AptitudeSubmitResult,
  HRInterviewQuestion,
  PlacementOverview,
  ResumeInterviewResult,
  StudyDocument,
  TechnicalInterviewQuestion,
} from '../types'
import { Badge } from '../components/ui/Badge'

type TabKey = 'overview' | 'aptitude' | 'technical' | 'hr'

export function PlacementPrepPage() {
  const { showToast } = useToast()
  const [tab, setTab] = useState<TabKey>('overview')
  const [loading, setLoading] = useState(true)

  const [overview, setOverview] = useState<PlacementOverview | null>(null)
  const [documents, setDocuments] = useState<StudyDocument[]>([])
  const [selectedResumeId, setSelectedResumeId] = useState<number>(0)
  const [targetRole, setTargetRole] = useState<string>('')
  const [resumeResult, setResumeResult] = useState<ResumeInterviewResult | null>(null)
  const [generatingResume, setGeneratingResume] = useState(false)

  // Checklist form
  const [newTaskTitle, setNewTaskTitle] = useState('')
  const [newTaskCat, setNewTaskCat] = useState('DSA')
  const [addingTask, setAddingTask] = useState(false)

  // Aptitude
  const [aptCategory, setAptCategory] = useState('All')
  const [aptDiff, setAptDiff] = useState('all')
  const [aptCount, setAptCount] = useState(8)
  const [aptSetInfo, setAptSetInfo] = useState<{ set_number: number; total_pool: number; unseen_remaining: number }>({
    set_number: 1,
    total_pool: 42,
    unseen_remaining: 42,
  })
  const [aptQuestions, setAptQuestions] = useState<AptitudeQuestion[]>([])
  const [aptAnswers, setAptAnswers] = useState<Record<string, number>>({})
  const [aptResult, setAptResult] = useState<AptitudeSubmitResult | null>(null)
  const [aptLoading, setAptLoading] = useState(false)
  const [aptSubmitting, setAptSubmitting] = useState(false)

  // Technical
  const [techList, setTechList] = useState<TechnicalInterviewQuestion[]>([])
  const [techTopic, setTechTopic] = useState('All')
  const [techSearch, setTechSearch] = useState('')
  const [expandedTech, setExpandedTech] = useState<Set<string>>(new Set())

  // HR
  const [hrList, setHrList] = useState<HRInterviewQuestion[]>([])
  const [hrDrafts, setHrDrafts] = useState<Record<string, string>>({})
  const [savingHr, setSavingHr] = useState<string | null>(null)
  const [expandedHr, setExpandedHr] = useState<Set<string>>(new Set(['hr-1']))

  const loadAll = useCallback(async () => {
    try {
      const [ov, docs, tech, hr] = await Promise.all([
        api.getPlacementOverview(),
        api.listDocuments(),
        api.getTechnicalBank(),
        api.getHrBank(),
      ])
      setOverview(ov)
      const ready = docs.filter((d) => d.status === 'ready')
      setDocuments(ready)
      const resumeGuess = ready.find((d) => d.filename.toLowerCase().includes('resume')) || ready[0]
      if (resumeGuess && !selectedResumeId) setSelectedResumeId(resumeGuess.id)
      setTechList(tech)
      setHrList(hr)
      const draftMap: Record<string, string> = {}
      hr.forEach((item) => {
        draftMap[item.id] = item.draft_answer || ''
      })
      setHrDrafts(draftMap)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load placement prep', 'error')
    } finally {
      setLoading(false)
    }
  }, [showToast, selectedResumeId])

  const loadAptitude = useCallback(
    async (cat = aptCategory, diff = aptDiff, cnt = aptCount) => {
      setAptLoading(true)
      setAptResult(null)
      setAptAnswers({})
      try {
        const batch = await api.getAptitudeQuestions(cat, diff, cnt)
        setAptQuestions(batch.questions)
        setAptSetInfo({
          set_number: batch.set_number,
          total_pool: batch.total_pool,
          unseen_remaining: batch.unseen_remaining,
        })
      } catch (err) {
        showToast(err instanceof Error ? err.message : 'Failed to load aptitude test', 'error')
      } finally {
        setAptLoading(false)
      }
    },
    [aptCategory, aptDiff, aptCount, showToast]
  )

  useEffect(() => {
    loadAll()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    if (tab === 'aptitude' && aptQuestions.length === 0 && !aptResult) {
      loadAptitude(aptCategory, aptDiff)
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tab])

  const refreshOverview = async () => {
    const ov = await api.getPlacementOverview()
    setOverview(ov)
  }

  const handleAddChecklist = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!newTaskTitle.trim()) return
    setAddingTask(true)
    try {
      await api.addPlacementChecklistItem(newTaskTitle.trim(), newTaskCat)
      setNewTaskTitle('')
      await refreshOverview()
      showToast('Added to placement checklist')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not add item', 'error')
    } finally {
      setAddingTask(false)
    }
  }

  const handleToggleChecklist = async (id: number, completed: boolean) => {
    try {
      await api.togglePlacementChecklistItem(id, !completed)
      await refreshOverview()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Update failed', 'error')
    }
  }

  const handleDeleteChecklist = async (id: number) => {
    try {
      await api.deletePlacementChecklistItem(id)
      await refreshOverview()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed', 'error')
    }
  }

  const handleGenerateResumeQs = async (roleOverride?: string) => {
    if (!selectedResumeId) {
      showToast('Upload your Resume PDF first in My Documents.', 'info')
      return
    }
    setGeneratingResume(true)
    try {
      const res = await api.generateResumeQuestions(
        selectedResumeId,
        roleOverride !== undefined ? roleOverride : targetRole || undefined
      )
      setResumeResult(res)
      setTargetRole(res.selected_role)
      showToast(`Resume analyzed for ${res.selected_role} — ${res.overall_score}% match!`)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Generation failed', 'error')
    } finally {
      setGeneratingResume(false)
    }
  }

  const handleSubmitAptitude = async () => {
    const remaining = aptQuestions.length - Object.keys(aptAnswers).length
    if (remaining > 0) {
      showToast(`Please answer all questions (${remaining} remaining).`, 'info')
      return
    }
    setAptSubmitting(true)
    try {
      const res = await api.submitAptitudeTest({
        answers: aptAnswers,
        question_ids: aptQuestions.map((q) => q.id),
        category: aptCategory,
      })
      setAptResult(res)
      await refreshOverview()
      showToast(`Aptitude graded! ${res.score}/${res.total_questions} (${res.percentage}%)`)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Submission failed', 'error')
    } finally {
      setAptSubmitting(false)
    }
  }

  const handleToggleMastered = async (id: string) => {
    try {
      const res = await api.toggleTechnicalMastered(id)
      setTechList((prev) => prev.map((q) => (q.id === id ? { ...q, mastered: res.mastered } : q)))
      await refreshOverview()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Update failed', 'error')
    }
  }

  const handleSaveHr = async (id: string) => {
    setSavingHr(id)
    try {
      await api.saveHrDraft(id, hrDrafts[id] || '')
      await refreshOverview()
      showToast('HR answer draft saved!')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Save failed', 'error')
    } finally {
      setSavingHr(null)
    }
  }

  if (loading || !overview) {
    return (
      <div className="flex h-64 items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-royal-600" />
      </div>
    )
  }

  const techTopics = ['All', ...Array.from(new Set(techList.map((t) => t.topic)))]
  const filteredTech = techList.filter((t) => {
    if (techTopic !== 'All' && t.topic !== techTopic) return false
    if (techSearch.trim()) {
      const n = techSearch.toLowerCase()
      return (
        t.question.toLowerCase().includes(n) ||
        t.answer.toLowerCase().includes(n) ||
        t.topic.toLowerCase().includes(n)
      )
    }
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
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <h2 className="text-xl font-bold text-navy-900">Placement Preparation</h2>
          <p className="mt-1 text-sm text-slate-500">
            Practice Aptitude &amp; Reasoning tests, master core CS technical interviews, draft STAR HR answers, and generate questions from your uploaded Resume.
          </p>
        </div>
        <div className="inline-flex items-center gap-2 rounded-xl border border-royal-200 bg-royal-50 px-4 py-2">
          <Target className="h-4 w-4 text-royal-600" />
          <span className="text-xs font-semibold text-navy-900">
            Readiness: <span className="text-royal-700">{overview.readiness_score}%</span>
          </span>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 pb-3">
        {(
          [
            { key: 'overview', label: 'Overview & Resume AI', icon: Briefcase },
            { key: 'aptitude', label: 'Aptitude Practice', icon: Award },
            { key: 'technical', label: `Technical Q&A (${overview.tech_mastered}/${overview.tech_total})`, icon: Code2 },
            { key: 'hr', label: `HR & Behavioral (${overview.hr_drafted}/${overview.hr_total})`, icon: MessageSquare },
          ] as Array<{ key: TabKey; label: string; icon: React.FC<{ className?: string }> }>
        ).map((t) => {
          const Icon = t.icon
          const active = tab === t.key
          return (
            <button
              key={t.key}
              onClick={() => setTab(t.key)}
              className={`inline-flex items-center gap-2 rounded-lg px-4 py-2 text-xs font-semibold transition-all ${
                active
                  ? 'bg-navy-900 text-white shadow-sm'
                  : 'border border-slate-200 bg-white text-slate-600 hover:bg-slate-50 hover:text-navy-900'
              }`}
            >
              <Icon className="h-4 w-4" />
              {t.label}
            </button>
          )
        })}
      </div>

      {/* ==================== TAB 1: OVERVIEW & RESUME AI ==================== */}
      {tab === 'overview' && (
        <div className="space-y-6">
          {/* KPIs */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="surface-card p-5">
              <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Aptitude Avg.</p>
              <p className="mt-2 text-3xl font-bold text-navy-900">
                {overview.aptitude_attempts_count > 0 ? `${overview.aptitude_avg}%` : '—'}
              </p>
              <p className="mt-1 text-xs text-slate-500">{overview.aptitude_attempts_count} attempt(s)</p>
            </div>
            <div className="surface-card p-5">
              <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Technical Mastered</p>
              <p className="mt-2 text-3xl font-bold text-navy-900">
                {overview.tech_mastered}/{overview.tech_total}
              </p>
              <p className="mt-1 text-xs text-slate-500">DSA, DBMS, OS, CN, OOPs, ML</p>
            </div>
            <div className="surface-card p-5">
              <p className="text-xs font-medium uppercase tracking-wide text-slate-500">HR Answers Saved</p>
              <p className="mt-2 text-3xl font-bold text-navy-900">
                {overview.hr_drafted}/{overview.hr_total}
              </p>
              <p className="mt-1 text-xs text-slate-500">STAR-framework drafts</p>
            </div>
            <div className="surface-card p-5">
              <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Checklist Progress</p>
              <p className="mt-2 text-3xl font-bold text-navy-900">
                {overview.checklist_done}/{overview.checklist_total}
              </p>
              <p className="mt-1 text-xs text-slate-500">Placement milestones</p>
            </div>
          </div>

          <div className="grid gap-6 lg:grid-cols-12">
            {/* Resume-Based Role Analyzer & Interview Generator */}
            <div className="surface-card space-y-4 p-6 lg:col-span-7">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-royal-50 text-royal-600">
                    <FileSearch className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-semibold text-navy-900">Resume Analyzer &amp; Role-Based Interview AI</h3>
                    <p className="text-xs text-slate-500">Auto-detects your target role, scores ATS readiness, and tailors questions</p>
                  </div>
                </div>
                {resumeResult && (
                  <Badge variant="navy">Detected: {resumeResult.detected_role}</Badge>
                )}
              </div>

              <div className="grid gap-2.5 sm:grid-cols-12">
                <select
                  value={selectedResumeId}
                  onChange={(e) => {
                    setSelectedResumeId(Number(e.target.value))
                    setTargetRole('')
                  }}
                  className="input-field sm:col-span-5"
                >
                  {documents.length === 0 && <option value={0}>Upload a Resume PDF first</option>}
                  {documents.map((d) => (
                    <option key={d.id} value={d.id}>
                      {d.filename}
                    </option>
                  ))}
                </select>
                <select
                  value={targetRole}
                  onChange={(e) => {
                    setTargetRole(e.target.value)
                    if (selectedResumeId && resumeResult) {
                      handleGenerateResumeQs(e.target.value)
                    }
                  }}
                  className="input-field sm:col-span-4"
                >
                  <option value="">Auto-detect Role</option>
                  {(resumeResult?.available_roles || [
                    'Data Analyst',
                    'Data Scientist',
                    'AI / ML Engineer',
                    'Software Developer / SDE',
                    'Full Stack Developer',
                    'Frontend Developer',
                    'Backend Developer',
                    'Business Analyst',
                    'Cloud / DevOps Engineer',
                  ]).map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>
                <button
                  onClick={() => handleGenerateResumeQs()}
                  disabled={generatingResume || !selectedResumeId}
                  className="btn-primary shrink-0 sm:col-span-3"
                >
                  {generatingResume ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
                  Analyze
                </button>
              </div>

              {resumeResult && (
                <div className="space-y-5 border-t border-slate-100 pt-4">
                  {/* Overall Score + Breakdown */}
                  <div className="grid gap-4 sm:grid-cols-12">
                    <div className="flex flex-col items-center justify-center rounded-xl border border-slate-200 bg-slate-50/70 p-4 text-center sm:col-span-4">
                      <span
                        className={`text-4xl font-extrabold tabular-nums ${
                          resumeResult.overall_score >= 75
                            ? 'text-emerald-600'
                            : resumeResult.overall_score >= 55
                            ? 'text-royal-600'
                            : 'text-amber-600'
                        }`}
                      >
                        {resumeResult.overall_score}%
                      </span>
                      <p className="mt-1 text-xs font-semibold text-navy-900">Resume Accuracy</p>
                      <p className="mt-0.5 text-[11px] text-slate-500">
                        {resumeResult.selected_role} · {resumeResult.word_count} words
                      </p>
                    </div>

                    <div className="space-y-2.5 sm:col-span-8">
                      {resumeResult.score_breakdown.map((b) => (
                        <div key={b.label}>
                          <div className="mb-1 flex items-center justify-between text-[11px]">
                            <span className="font-medium text-slate-700">
                              {b.label} <span className="text-slate-400">({b.weight})</span>
                            </span>
                            <span className="font-bold text-navy-900">{b.score}%</span>
                          </div>
                          <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-100">
                            <div
                              className={`h-full rounded-full ${
                                b.score >= 75 ? 'bg-emerald-500' : b.score >= 50 ? 'bg-royal-600' : 'bg-amber-500'
                              }`}
                              style={{ width: `${b.score}%` }}
                            />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Matched vs Missing Core Skills */}
                  <div className="grid gap-3 sm:grid-cols-2">
                    <div className="rounded-lg border border-emerald-200/70 bg-emerald-50/40 p-3">
                      <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-emerald-800">
                        Matched {resumeResult.selected_role} Skills ({resumeResult.matched_core_skills.length})
                      </p>
                      <div className="flex flex-wrap gap-1.5">
                        {resumeResult.matched_core_skills.length === 0 ? (
                          <span className="text-[11px] text-slate-500">None detected yet</span>
                        ) : (
                          resumeResult.matched_core_skills.map((sk) => (
                            <Badge key={sk} variant="green">{sk}</Badge>
                          ))
                        )}
                      </div>
                    </div>

                    <div className="rounded-lg border border-amber-200/70 bg-amber-50/40 p-3">
                      <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-amber-800">
                        Missing Recommended Skills ({resumeResult.missing_core_skills.length})
                      </p>
                      <div className="flex flex-wrap gap-1.5">
                        {resumeResult.missing_core_skills.length === 0 ? (
                          <span className="text-[11px] text-emerald-700">All core skills covered!</span>
                        ) : (
                          resumeResult.missing_core_skills.map((sk) => (
                            <Badge key={sk} variant="amber">{sk}</Badge>
                          ))
                        )}
                      </div>
                    </div>
                  </div>

                  {/* Actionable Improvement Tips */}
                  {resumeResult.tips.length > 0 && (
                    <div className="rounded-lg border border-slate-200 bg-white p-3.5">
                      <p className="mb-1.5 text-[11px] font-semibold uppercase tracking-wider text-royal-600">
                        How to Improve Your Score
                      </p>
                      <ul className="space-y-1 text-xs text-slate-700">
                        {resumeResult.tips.map((tip, i) => (
                          <li key={i} className="flex items-start gap-2">
                            <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-royal-600" />
                            <span>{tip}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {/* Tailored Role Interview Questions */}
                  <div>
                    <p className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                      Tailored Questions for {resumeResult.selected_role} ({resumeResult.questions.length})
                    </p>
                    <div className="max-h-72 space-y-2.5 overflow-y-auto pr-1">
                      {resumeResult.questions.map((rq, idx) => (
                        <div key={idx} className="rounded-lg border border-slate-200 bg-slate-50/70 p-3">
                          <div className="mb-1 flex items-center gap-2">
                            <Badge variant="navy">{rq.skill}</Badge>
                            <span className="text-[10px] font-medium text-slate-500">{rq.type}</span>
                          </div>
                          <p className="text-xs leading-relaxed text-slate-800">{rq.question}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              )}
            </div>

            {/* Placement Checklist */}
            <div className="surface-card space-y-4 p-6 lg:col-span-5">
              <h3 className="text-sm font-semibold text-navy-900">Placement Prep Checklist</h3>
              <form onSubmit={handleAddChecklist} className="flex gap-2">
                <input
                  type="text"
                  value={newTaskTitle}
                  onChange={(e) => setNewTaskTitle(e.target.value)}
                  placeholder="Add milestone (e.g., Practice TCS NQT mock)..."
                  className="input-field flex-1 py-2 text-xs"
                />
                <select
                  value={newTaskCat}
                  onChange={(e) => setNewTaskCat(e.target.value)}
                  className="input-field w-28 py-2 text-xs"
                >
                  <option value="DSA">DSA</option>
                  <option value="Core CS">Core CS</option>
                  <option value="Aptitude">Aptitude</option>
                  <option value="Resume">Resume</option>
                  <option value="HR">HR</option>
                </select>
                <button type="submit" disabled={addingTask} className="btn-navy px-3 py-2">
                  <Plus className="h-4 w-4" />
                </button>
              </form>

              <ul className="divide-y divide-slate-100">
                {overview.checklist.map((item) => (
                  <li key={item.id} className="flex items-center justify-between gap-2 py-2.5">
                    <button
                      onClick={() => handleToggleChecklist(item.id, item.completed)}
                      className="flex min-w-0 flex-1 items-center gap-2.5 text-left"
                    >
                      {item.completed ? (
                        <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />
                      ) : (
                        <Circle className="h-4 w-4 shrink-0 text-slate-300" />
                      )}
                      <span
                        className={`truncate text-sm ${
                          item.completed ? 'text-slate-400 line-through' : 'text-navy-900'
                        }`}
                      >
                        {item.title}
                      </span>
                    </button>
                    <div className="flex items-center gap-2">
                      <Badge variant="slate">{item.category}</Badge>
                      <button
                        onClick={() => handleDeleteChecklist(item.id)}
                        className="text-slate-400 hover:text-red-600"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          </div>

          {/* Recent Aptitude Attempts */}
          {overview.recent_attempts.length > 0 && (
            <div className="surface-card overflow-hidden">
              <div className="border-b border-slate-100 px-6 py-3.5">
                <h3 className="text-sm font-semibold text-navy-900">Recent Aptitude Attempts</h3>
              </div>
              <div className="divide-y divide-slate-100">
                {overview.recent_attempts.map((a) => (
                  <div key={a.id} className="flex items-center justify-between px-6 py-3 text-sm">
                    <div>
                      <span className="font-medium text-navy-900">{a.category} Aptitude</span>
                      <span className="ml-2 text-xs text-slate-400">{formatRelativeTime(a.created_at)}</span>
                    </div>
                    <Badge variant={a.percentage >= 70 ? 'green' : 'amber'}>
                      {a.score}/{a.total_questions} ({a.percentage}%)
                    </Badge>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* ==================== TAB 2: APTITUDE TEST ==================== */}
      {tab === 'aptitude' && (
        <div className="space-y-4">
          <div className="surface-card flex flex-wrap items-center justify-between gap-3 p-4">
            <div className="flex flex-wrap items-center gap-2">
              {['All', 'Quantitative', 'Logical', 'Verbal'].map((c) => (
                <button
                  key={c}
                  onClick={() => {
                    setAptCategory(c)
                    loadAptitude(c, aptDiff)
                  }}
                  className={`rounded-lg border px-3 py-1.5 text-xs font-semibold transition-colors ${
                    aptCategory === c
                      ? 'border-royal-600 bg-royal-600 text-white'
                      : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  {c}
                </button>
              ))}
              <select
                value={aptDiff}
                onChange={(e) => {
                  setAptDiff(e.target.value)
                  loadAptitude(aptCategory, e.target.value, aptCount)
                }}
                className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700"
              >
                <option value="all">All Difficulty</option>
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
              <select
                value={aptCount}
                onChange={(e) => {
                  const nextCnt = Number(e.target.value)
                  setAptCount(nextCnt)
                  loadAptitude(aptCategory, aptDiff, nextCnt)
                }}
                className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700"
              >
                {[5, 8, 10, 12, 15].map((n) => (
                  <option key={n} value={n}>
                    {n} Questions
                  </option>
                ))}
              </select>
              <Badge variant="blue">
                Set #{aptSetInfo.set_number} · {aptSetInfo.unseen_remaining}/{aptSetInfo.total_pool} fresh
              </Badge>
            </div>

            {aptResult && (
              <div className="flex items-center gap-3">
                <Badge variant={aptResult.percentage >= 70 ? 'green' : 'amber'}>
                  Score: {aptResult.score}/{aptResult.total_questions} ({aptResult.percentage}%)
                </Badge>
                <button
                  onClick={() => loadAptitude(aptCategory, aptDiff, aptCount)}
                  className="btn-primary px-3 py-1.5 text-xs"
                >
                  <RotateCcw className="h-3.5 w-3.5" />
                  Next Fresh Quiz
                </button>
              </div>
            )}
          </div>

          {aptLoading ? (
            <div className="flex h-40 items-center justify-center">
              <Loader2 className="h-6 w-6 animate-spin text-royal-600" />
            </div>
          ) : (
            <>
              <div className="space-y-4">
                {(aptResult ? aptResult.results : aptQuestions).map((q, idx) => {
                  const done = Boolean(aptResult)
                  return (
                    <div key={q.id} className="surface-card p-5">
                      <div className="mb-2 flex items-center gap-2">
                        <span className="rounded-md bg-navy-900 px-2 py-0.5 text-xs font-semibold text-white">
                          Q{idx + 1}
                        </span>
                        <Badge variant="blue">{q.category}</Badge>
                        {diffBadge(q.difficulty)}
                      </div>
                      <p className="mt-2 text-sm font-medium text-navy-900">{q.question}</p>

                      <div className="mt-3 grid gap-2 sm:grid-cols-2">
                        {q.options.map((opt, oi) => {
                          const selected = done ? q.selected_index === oi : aptAnswers[q.id] === oi
                          const isCorrect = done && q.correct_index === oi
                          const isWrong = done && selected && !isCorrect

                          let cls = 'border-slate-200 bg-white text-slate-700 hover:border-royal-300'
                          if (!done && selected) cls = 'border-royal-600 bg-royal-50 text-navy-900 ring-1 ring-royal-600/20'
                          else if (isCorrect) cls = 'border-emerald-400 bg-emerald-50 text-emerald-900'
                          else if (isWrong) cls = 'border-red-300 bg-red-50 text-red-900'

                          return (
                            <button
                              key={oi}
                              disabled={done}
                              onClick={() => setAptAnswers((prev) => ({ ...prev, [q.id]: oi }))}
                              className={`flex items-center justify-between gap-2 rounded-lg border px-3.5 py-2.5 text-left text-sm transition-all ${cls}`}
                            >
                              <span>
                                <strong>{['A', 'B', 'C', 'D'][oi]}.</strong> {opt}
                              </span>
                              {isCorrect && <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />}
                              {isWrong && <XCircle className="h-4 w-4 shrink-0 text-red-600" />}
                            </button>
                          )
                        })}
                      </div>

                      {done && q.explanation && (
                        <div className="mt-3 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs leading-relaxed text-slate-700">
                          <strong className="text-navy-900">Solution:</strong> {q.explanation}
                        </div>
                      )}
                    </div>
                  )
                })}
              </div>

              {!aptResult && aptQuestions.length > 0 && (
                <div className="flex justify-end pb-4">
                  <button onClick={handleSubmitAptitude} disabled={aptSubmitting} className="btn-primary px-6">
                    {aptSubmitting ? <Loader2 className="h-4 w-4 animate-spin" /> : 'Submit Aptitude Test'}
                  </button>
                </div>
              )}
            </>
          )}
        </div>
      )}

      {/* ==================== TAB 3: TECHNICAL INTERVIEW Q&A ==================== */}
      {tab === 'technical' && (
        <div className="space-y-4">
          <div className="surface-card flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
            <div className="flex flex-wrap gap-1.5">
              {techTopics.map((tp) => (
                <button
                  key={tp}
                  onClick={() => setTechTopic(tp)}
                  className={`rounded-lg border px-3 py-1.5 text-xs font-semibold transition-colors ${
                    techTopic === tp
                      ? 'border-navy-900 bg-navy-900 text-white'
                      : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  {tp}
                </button>
              ))}
            </div>
            <div className="relative w-full sm:w-64">
              <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                value={techSearch}
                onChange={(e) => setTechSearch(e.target.value)}
                placeholder="Search questions..."
                className="input-field py-1.5 pl-9 text-xs"
              />
            </div>
          </div>

          <div className="space-y-3">
            {filteredTech.map((q) => {
              const open = expandedTech.has(q.id)
              return (
                <div key={q.id} className="surface-card p-5">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge variant="navy">{q.topic}</Badge>
                      {diffBadge(q.difficulty)}
                    </div>
                    <button
                      onClick={() => handleToggleMastered(q.id)}
                      className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1 text-xs font-semibold transition-colors ${
                        q.mastered
                          ? 'border-emerald-300 bg-emerald-50 text-emerald-700'
                          : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                      }`}
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" />
                      {q.mastered ? 'Mastered' : 'Mark Mastered'}
                    </button>
                  </div>

                  <p className="mt-3 text-sm font-semibold text-navy-900">{q.question}</p>

                  <button
                    onClick={() =>
                      setExpandedTech((prev) => {
                        const n = new Set(prev)
                        if (n.has(q.id)) n.delete(q.id)
                        else n.add(q.id)
                        return n
                      })
                    }
                    className="mt-2.5 inline-flex items-center gap-1 text-xs font-semibold text-royal-600 hover:text-royal-700"
                  >
                    {open ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
                    {open ? 'Hide model answer' : 'View model answer'}
                  </button>

                  {open && (
                    <div className="mt-3 space-y-2 rounded-xl border border-slate-200 bg-slate-50/70 p-4 text-xs leading-relaxed text-slate-700">
                      <p>{q.answer}</p>
                      <p className="border-t border-slate-200 pt-2 text-royal-700">
                        <strong>Interview Tip:</strong> {q.tip}
                      </p>
                    </div>
                  )}
                </div>
              )
            })}
          </div>
        </div>
      )}

      {/* ==================== TAB 4: HR & BEHAVIORAL ==================== */}
      {tab === 'hr' && (
        <div className="space-y-4">
          {hrList.map((item) => {
            const open = expandedHr.has(item.id)
            return (
              <div key={item.id} className="surface-card p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Badge variant="blue">{item.category}</Badge>
                    <Badge variant="slate">{item.framework}</Badge>
                  </div>
                  {hrDrafts[item.id]?.trim() && <Badge variant="green">Draft Saved</Badge>}
                </div>

                <button
                  onClick={() =>
                    setExpandedHr((prev) => {
                      const n = new Set(prev)
                      if (n.has(item.id)) n.delete(item.id)
                      else n.add(item.id)
                      return n
                    })
                  }
                  className="mt-3 flex w-full items-center justify-between text-left"
                >
                  <span className="text-sm font-semibold text-navy-900">{item.question}</span>
                  {open ? (
                    <ChevronUp className="h-4 w-4 text-slate-400" />
                  ) : (
                    <ChevronDown className="h-4 w-4 text-slate-400" />
                  )}
                </button>

                {open && (
                  <div className="mt-4 space-y-3 border-t border-slate-100 pt-4">
                    <div className="rounded-xl border border-royal-100 bg-royal-50/50 p-3.5 text-xs leading-relaxed text-slate-700">
                      <p className="font-semibold text-navy-900">How to Structure Your Answer</p>
                      <p className="mt-1">{item.guidance}</p>
                      <ul className="mt-2 space-y-1 pl-4">
                        {item.sample_points.map((pt, i) => (
                          <li key={i} className="list-disc">{pt}</li>
                        ))}
                      </ul>
                    </div>

                    <div>
                      <label className="mb-1.5 block text-xs font-semibold text-slate-700">
                        Your Personal Answer Draft
                      </label>
                      <textarea
                        rows={4}
                        value={hrDrafts[item.id] || ''}
                        onChange={(e) => setHrDrafts((prev) => ({ ...prev, [item.id]: e.target.value }))}
                        placeholder="Write your personalized answer here so you can review it before interviews..."
                        className="input-field resize-y text-sm"
                      />
                    </div>

                    <div className="flex justify-end">
                      <button
                        onClick={() => handleSaveHr(item.id)}
                        disabled={savingHr === item.id}
                        className="btn-primary px-4 py-2 text-xs"
                      >
                        {savingHr === item.id ? (
                          <Loader2 className="h-3.5 w-3.5 animate-spin" />
                        ) : (
                          <Save className="h-3.5 w-3.5" />
                        )}
                        Save Draft
                      </button>
                    </div>
                  </div>
                )}
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
