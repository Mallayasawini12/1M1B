import React, { useCallback, useEffect, useState } from 'react'
import {
  Award,
  BrainCircuit,
  CheckCircle2,
  Loader2,
  RotateCcw,
  Sparkles,
  Trash2,
  XCircle,
} from 'lucide-react'
import { api } from '../lib/api'
import { useToast } from '../context/ToastContext'
import { formatRelativeTime } from '../lib/utils'
import type { Quiz, StudyDocument } from '../types'
import { Badge } from '../components/ui/Badge'
import { EmptyState } from '../components/ui/EmptyState'

export function QuizPage() {
  const { showToast } = useToast()
  const [documents, setDocuments] = useState<StudyDocument[]>([])
  const [quizzes, setQuizzes] = useState<Quiz[]>([])
  const [activeQuiz, setActiveQuiz] = useState<Quiz | null>(null)
  const [answers, setAnswers] = useState<Record<string, number>>({})

  const [docId, setDocId] = useState<number>(0)
  const [numQuestions, setNumQuestions] = useState(5)
  const [difficulty, setDifficulty] = useState('medium')

  const [loading, setLoading] = useState(true)
  const [generating, setGenerating] = useState(false)
  const [submitting, setSubmitting] = useState(false)

  const loadData = useCallback(async () => {
    try {
      const [docs, list] = await Promise.all([api.listDocuments(), api.listQuizzes()])
      const ready = docs.filter((d) => d.status === 'ready')
      setDocuments(ready)
      setQuizzes(list)
      if (ready.length > 0) setDocId(ready[0].id)
      if (list.length > 0) setActiveQuiz(list[0])
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load quizzes', 'error')
    } finally {
      setLoading(false)
    }
  }, [showToast])

  useEffect(() => {
    loadData()
  }, [loadData])

  const handleGenerate = async () => {
    if (!docId) {
      showToast('Please select a document first.', 'error')
      return
    }
    setGenerating(true)
    try {
      const created = await api.generateQuiz({
        document_id: docId,
        num_questions: numQuestions,
        difficulty,
      })
      setQuizzes((prev) => [created, ...prev])
      setActiveQuiz(created)
      setAnswers({})
      showToast('Interactive quiz generated!')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to generate quiz', 'error')
    } finally {
      setGenerating(false)
    }
  }

  const handleSubmit = async () => {
    if (!activeQuiz) return
    const unanswered = activeQuiz.questions.length - Object.keys(answers).length
    if (unanswered > 0) {
      showToast(`Please answer all questions (${unanswered} remaining).`, 'info')
      return
    }
    setSubmitting(true)
    try {
      const graded = await api.submitQuiz(activeQuiz.id, answers)
      setActiveQuiz(graded)
      setQuizzes((prev) => prev.map((q) => (q.id === graded.id ? graded : q)))
      showToast(`Quiz graded! Score: ${graded.score}/${graded.total_questions} (${graded.percentage}%)`)
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not submit quiz', 'error')
    } finally {
      setSubmitting(false)
    }
  }

  const selectQuiz = async (quiz: Quiz) => {
    setActiveQuiz(quiz)
    setAnswers({})
  }

  const handleDeleteQuiz = async (e: React.MouseEvent, id: number) => {
    e.stopPropagation()
    try {
      await api.deleteQuiz(id)
      const next = quizzes.filter((q) => q.id !== id)
      setQuizzes(next)
      if (activeQuiz?.id === id) {
        setActiveQuiz(next[0] || null)
        setAnswers({})
      }
      showToast('Quiz deleted')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Delete failed', 'error')
    }
  }

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-royal-600" />
      </div>
    )
  }

  const isCompleted = Boolean(activeQuiz?.completed_at)
  const answeredCount = Object.keys(answers).length

  return (
    <div className="space-y-6">
      <div>
        <h2 className="text-xl font-bold text-navy-900">AI Quiz Generator</h2>
        <p className="mt-1 text-sm text-slate-500">
          Test your understanding with auto-generated multiple-choice questions, instant grading, explanations, and score history.
        </p>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Generator + History */}
        <div className="space-y-5 lg:col-span-4">
          <div className="surface-card space-y-4 p-5">
            <h3 className="text-sm font-semibold text-navy-900">Create New Quiz</h3>
            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-700">Source Document</label>
              <select
                value={docId}
                onChange={(e) => setDocId(Number(e.target.value))}
                className="input-field"
              >
                {documents.length === 0 && <option value={0}>No documents available</option>}
                {documents.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.filename}
                  </option>
                ))}
              </select>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-slate-700">Questions</label>
                <select
                  value={numQuestions}
                  onChange={(e) => setNumQuestions(Number(e.target.value))}
                  className="input-field"
                >
                  {[4, 5, 6, 8, 10].map((n) => (
                    <option key={n} value={n}>
                      {n} MCQs
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-slate-700">Difficulty</label>
                <select
                  value={difficulty}
                  onChange={(e) => setDifficulty(e.target.value)}
                  className="input-field"
                >
                  <option value="easy">Easy</option>
                  <option value="medium">Medium</option>
                  <option value="hard">Hard</option>
                </select>
              </div>
            </div>

            <button
              onClick={handleGenerate}
              disabled={generating || !docId}
              className="btn-primary w-full"
            >
              {generating ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Building Quiz...
                </>
              ) : (
                <>
                  <Sparkles className="h-4 w-4" />
                  Generate MCQ Quiz
                </>
              )}
            </button>
          </div>

          <div className="surface-card p-5">
            <h3 className="mb-3 text-sm font-semibold text-navy-900">Quiz History</h3>
            {quizzes.length === 0 ? (
              <p className="text-xs text-slate-400">Your quizzes will appear here.</p>
            ) : (
              <div className="max-h-72 space-y-2 overflow-y-auto">
                {quizzes.map((q) => (
                  <div
                    key={q.id}
                    onClick={() => selectQuiz(q)}
                    className={`group cursor-pointer rounded-lg border p-3 transition-colors ${
                      activeQuiz?.id === q.id
                        ? 'border-royal-300 bg-royal-50/70'
                        : 'border-slate-200 bg-white hover:bg-slate-50'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <p className="truncate text-xs font-semibold text-navy-900">{q.title}</p>
                      <div className="flex items-center gap-1.5">
                        {q.percentage !== null ? (
                          <Badge variant={q.percentage >= 70 ? 'green' : 'amber'}>
                            {q.percentage}%
                          </Badge>
                        ) : (
                          <Badge variant="blue">In Progress</Badge>
                        )}
                        <button
                          onClick={(e) => handleDeleteQuiz(e, q.id)}
                          className="rounded p-0.5 text-slate-400 transition-colors hover:bg-red-50 hover:text-red-600"
                          title="Delete quiz"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </div>
                    <p className="mt-1 text-[11px] text-slate-500">
                      {q.total_questions} questions · {q.difficulty} · {formatRelativeTime(q.created_at)}
                    </p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Active Quiz Area */}
        <div className="space-y-4 lg:col-span-8">
          {!activeQuiz ? (
            <EmptyState
              icon={<BrainCircuit className="h-6 w-6" />}
              title="Ready to test your knowledge?"
              description="Generate a customized multiple-choice quiz from any uploaded document and receive instant feedback with explanations."
            />
          ) : (
            <>
              {/* Header / Score Card */}
              <div className="surface-card p-5">
                <div className="flex flex-wrap items-center justify-between gap-4">
                  <div>
                    <h3 className="text-base font-bold text-navy-900">{activeQuiz.title}</h3>
                    <p className="mt-0.5 text-xs text-slate-500">
                      {activeQuiz.total_questions} questions · Difficulty: <span className="capitalize">{activeQuiz.difficulty}</span>
                    </p>
                  </div>

                  {isCompleted ? (
                    <div className="flex items-center gap-3 rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-2">
                      <Award className="h-5 w-5 text-emerald-700" />
                      <div>
                        <p className="text-sm font-bold text-emerald-900">
                          {activeQuiz.score} / {activeQuiz.total_questions} ({activeQuiz.percentage}%)
                        </p>
                        <p className="text-[11px] text-emerald-700">Final Score</p>
                      </div>
                    </div>
                  ) : (
                    <div className="text-right">
                      <p className="text-xs font-semibold text-navy-900">
                        {answeredCount} of {activeQuiz.total_questions} answered
                      </p>
                      <div className="mt-1.5 h-2 w-40 overflow-hidden rounded-full bg-slate-100">
                        <div
                          className="h-full rounded-full bg-royal-600 transition-all"
                          style={{
                            width: `${(answeredCount / Math.max(activeQuiz.total_questions, 1)) * 100}%`,
                          }}
                        />
                      </div>
                    </div>
                  )}
                </div>
              </div>

              {/* Questions */}
              <div className="space-y-4">
                {activeQuiz.questions.map((q, qIdx) => (
                  <div key={q.id} className="surface-card p-5">
                    <div className="mb-2 flex items-center justify-between gap-2">
                      <div className="flex items-center gap-2">
                        <span className="rounded-md bg-navy-900 px-2 py-0.5 text-xs font-semibold text-white">
                          Q{qIdx + 1}
                        </span>
                        <Badge variant="slate">{q.topic}</Badge>
                      </div>
                      <span className="text-xs text-slate-400">{q.page_reference}</span>
                    </div>

                    <p className="mt-2 text-sm font-medium leading-relaxed text-navy-900">
                      {q.question}
                    </p>

                    <div className="mt-4 space-y-2">
                      {q.options.map((opt, optIdx) => {
                        const letter = ['A', 'B', 'C', 'D'][optIdx] || String(optIdx + 1)
                        const isSelected = isCompleted
                          ? q.selected_index === optIdx
                          : answers[q.id] === optIdx
                        const isCorrectOpt = isCompleted && q.correct_index === optIdx
                        const isWrongSelected = isCompleted && isSelected && !isCorrectOpt

                        let cls =
                          'border-slate-200 bg-white text-slate-700 hover:border-royal-300 hover:bg-royal-50/40'
                        if (!isCompleted && isSelected) {
                          cls = 'border-royal-600 bg-royal-50 text-navy-900 ring-1 ring-royal-600/20'
                        } else if (isCorrectOpt) {
                          cls = 'border-emerald-400 bg-emerald-50 text-emerald-900'
                        } else if (isWrongSelected) {
                          cls = 'border-red-300 bg-red-50 text-red-900'
                        }

                        return (
                          <button
                            key={optIdx}
                            type="button"
                            disabled={isCompleted}
                            onClick={() => setAnswers((prev) => ({ ...prev, [q.id]: optIdx }))}
                            className={`flex w-full items-center justify-between gap-3 rounded-lg border px-4 py-3 text-left text-sm transition-all ${cls}`}
                          >
                            <div className="flex items-center gap-3">
                              <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-md border border-current/20 text-xs font-bold">
                                {letter}
                              </span>
                              <span>{opt}</span>
                            </div>
                            {isCorrectOpt && <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-600" />}
                            {isWrongSelected && <XCircle className="h-4 w-4 shrink-0 text-red-600" />}
                          </button>
                        )
                      })}
                    </div>

                    {isCompleted && q.explanation && (
                      <div className="mt-4 rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs leading-relaxed text-slate-700">
                        <strong className="text-navy-900">Explanation:</strong> {q.explanation}
                      </div>
                    )}
                  </div>
                ))}
              </div>

              {/* Footer Action */}
              <div className="flex justify-end gap-3 pb-4">
                {isCompleted ? (
                  <button
                    onClick={handleGenerate}
                    disabled={generating || !docId}
                    className="btn-primary"
                  >
                    <RotateCcw className="h-4 w-4" />
                    Take Another Quiz
                  </button>
                ) : (
                  <button
                    onClick={handleSubmit}
                    disabled={submitting}
                    className="btn-primary px-6"
                  >
                    {submitting ? (
                      <>
                        <Loader2 className="h-4 w-4 animate-spin" />
                        Grading...
                      </>
                    ) : (
                      'Submit Answers'
                    )}
                  </button>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  )
}
