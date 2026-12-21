import React, { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  Calendar,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Circle,
  Loader2,
  Plus,
  Target,
  Trash2,
} from 'lucide-react'
import { api } from '../lib/api'
import { useToast } from '../context/ToastContext'
import type { ExamPrepData, StudyTask } from '../types'
import { Badge } from '../components/ui/Badge'
import { Modal } from '../components/ui/Modal'

export function ExamPrepPage() {
  const { showToast } = useToast()
  const [data, setData] = useState<ExamPrepData | null>(null)
  const [loading, setLoading] = useState(true)

  const [title, setTitle] = useState('')
  const [subject, setSubject] = useState('')
  const [dueDate, setDueDate] = useState('')
  const [priority, setPriority] = useState('medium')
  const [adding, setAdding] = useState(false)

  // Add Task popup modal & inline calendar state
  const [taskModalOpen, setTaskModalOpen] = useState(false)
  const [calMonth, setCalMonth] = useState(() => {
    const now = new Date()
    return new Date(now.getFullYear(), now.getMonth(), 1)
  })
  const [selectedDay, setSelectedDay] = useState<string>(() => {
    const now = new Date()
    const y = now.getFullYear()
    const m = String(now.getMonth() + 1).padStart(2, '0')
    const d = String(now.getDate()).padStart(2, '0')
    return `${y}-${m}-${d}`
  })

  const loadData = useCallback(async () => {
    try {
      const res = await api.getExamPrep()
      setData(res)
      if (!subject && res.subjects.length > 0) setSubject(res.subjects[0])
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to load exam preparation', 'error')
    } finally {
      setLoading(false)
    }
  }, [showToast, subject])

  useEffect(() => {
    loadData()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const handleAddTask = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!title.trim()) return
    setAdding(true)
    try {
      await api.createTask({
        title: title.trim(),
        subject: subject.trim() || 'General',
        due_date: dueDate,
        priority,
      })
      setTitle('')
      setDueDate(selectedDay)
      setTaskModalOpen(false)
      showToast('Study task added')
      await loadData()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not add task', 'error')
    } finally {
      setAdding(false)
    }
  }

  const toggleTask = async (id: number, completed: boolean) => {
    try {
      await api.updateTask(id, { completed: !completed })
      await loadData()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not update task', 'error')
    }
  }

  const deleteTask = async (id: number) => {
    try {
      await api.deleteTask(id)
      showToast('Task removed')
      await loadData()
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Could not delete task', 'error')
    }
  }

  if (loading || !data) {
    return (
      <div className="flex h-64 items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-royal-600" />
      </div>
    )
  }

  const prioBadge = (p: string) => {
    if (p === 'high') return <Badge variant="red">High</Badge>
    if (p === 'low') return <Badge variant="slate">Low</Badge>
    return <Badge variant="amber">Medium</Badge>
  }

  // Group tasks by YYYY-MM-DD due_date for calendar highlighting
  const tasksByDate: Record<string, StudyTask[]> = {}
  data.tasks.forEach((t) => {
    if (t.due_date && /^\d{4}-\d{2}-\d{2}$/.test(t.due_date)) {
      if (!tasksByDate[t.due_date]) tasksByDate[t.due_date] = []
      tasksByDate[t.due_date].push(t)
    }
  })
  const scheduledCount = Object.values(tasksByDate).reduce((sum, arr) => sum + arr.length, 0)

  const calYear = calMonth.getFullYear()
  const calMonIdx = calMonth.getMonth()
  const firstWeekday = new Date(calYear, calMonIdx, 1).getDay()
  const daysInMonth = new Date(calYear, calMonIdx + 1, 0).getDate()
  const todayStr = (() => {
    const n = new Date()
    return `${n.getFullYear()}-${String(n.getMonth() + 1).padStart(2, '0')}-${String(n.getDate()).padStart(2, '0')}`
  })()
  const monthLabel = calMonth.toLocaleDateString('en-US', { month: 'long', year: 'numeric' })
  const selectedDayTasks = tasksByDate[selectedDay] || []

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
        <div>
          <h2 className="text-xl font-bold text-navy-900">Exam Preparation</h2>
          <p className="mt-1 text-sm text-slate-500">
            Track readiness scores, identify weak topics from your quizzes, and organize your revision schedule.
          </p>
        </div>
        <Link to="/settings" className="btn-secondary text-xs">
          <Calendar className="h-3.5 w-3.5" />
          Edit Exam Date
        </Link>
      </div>

      {/* Overview KPIs */}
      <div className="grid gap-4 sm:grid-cols-3">
        <div className="surface-card p-5">
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Target Exam</p>
          <p className="mt-2 text-lg font-bold text-navy-900">{data.exam_name}</p>
          <p className="mt-1 text-xs text-royal-600">
            {data.days_remaining !== null
              ? data.days_remaining >= 0
                ? `${data.days_remaining} days remaining`
                : 'Exam date passed'
              : 'Set an exam date in Settings'}
          </p>
        </div>

        <div className="surface-card p-5">
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Readiness Score</p>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="text-3xl font-bold text-navy-900">{data.readiness_score}%</span>
            <Target className="h-4 w-4 text-royal-600" />
          </div>
          <div className="mt-2 h-2 w-full overflow-hidden rounded-full bg-slate-100">
            <div
              className="h-full rounded-full bg-royal-600 transition-all"
              style={{ width: `${Math.min(100, data.readiness_score)}%` }}
            />
          </div>
        </div>

        <div className="surface-card p-5">
          <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Daily Study Goal</p>
          <p className="mt-2 text-3xl font-bold text-navy-900">{data.daily_goal_minutes} min</p>
          <p className="mt-1 text-xs text-slate-500">
            {data.tasks.filter((t) => t.completed).length} of {data.tasks.length} tasks completed
          </p>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Calendar First + Study Checklist */}
        <div className="space-y-4 lg:col-span-7">
          <div className="surface-card space-y-4 p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Calendar className="h-4 w-4 text-royal-600" />
                <h3 className="text-sm font-semibold text-navy-900">Revision Task Calendar</h3>
                {scheduledCount > 0 && (
                  <span className="rounded-full bg-royal-50 px-2 py-0.5 text-[11px] font-semibold text-royal-700 ring-1 ring-royal-200">
                    {scheduledCount} scheduled
                  </span>
                )}
              </div>
              <button
                type="button"
                onClick={() => {
                  setDueDate(selectedDay)
                  setTaskModalOpen(true)
                }}
                className="btn-primary px-3 py-1.5 text-xs"
              >
                <Plus className="h-3.5 w-3.5" />
                Add Revision Task
              </button>
            </div>

            {/* Month Navigation */}
            <div className="flex items-center justify-between">
              <button
                type="button"
                onClick={() => setCalMonth(new Date(calYear, calMonIdx - 1, 1))}
                className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-50 hover:text-navy-900"
                aria-label="Previous month"
              >
                <ChevronLeft className="h-4 w-4" />
              </button>
              <h4 className="text-sm font-bold text-navy-900">{monthLabel}</h4>
              <button
                type="button"
                onClick={() => setCalMonth(new Date(calYear, calMonIdx + 1, 1))}
                className="rounded-lg border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-50 hover:text-navy-900"
                aria-label="Next month"
              >
                <ChevronRight className="h-4 w-4" />
              </button>
            </div>

            {/* Calendar Grid */}
            <div>
              <div className="mb-1.5 grid grid-cols-7 text-center text-[11px] font-semibold uppercase tracking-wide text-slate-400">
                {['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].map((d) => (
                  <div key={d} className="py-1">{d}</div>
                ))}
              </div>
              <div className="grid grid-cols-7 gap-1.5">
                {Array.from({ length: firstWeekday }).map((_, i) => (
                  <div key={`pad-${i}`} className="h-11" />
                ))}
                {Array.from({ length: daysInMonth }).map((_, idx) => {
                  const dayNum = idx + 1
                  const dateKey = `${calYear}-${String(calMonIdx + 1).padStart(2, '0')}-${String(dayNum).padStart(2, '0')}`
                  const dayTasks = tasksByDate[dateKey] || []
                  const hasTasks = dayTasks.length > 0
                  const hasHighPending = dayTasks.some((t) => !t.completed && t.priority === 'high')
                  const hasPending = dayTasks.some((t) => !t.completed)
                  const isToday = dateKey === todayStr
                  const isExamDay = Boolean(data.exam_date && dateKey === data.exam_date)
                  const isSelected = dateKey === selectedDay

                  let cellStyle = 'border-slate-100 bg-white text-slate-700 hover:bg-slate-50'
                  if (isExamDay) {
                    cellStyle = 'border-navy-900 bg-navy-900 text-white'
                  } else if (hasTasks && hasHighPending) {
                    cellStyle = 'border-red-200 bg-red-50 text-red-900 font-semibold'
                  } else if (hasTasks && hasPending) {
                    cellStyle = 'border-royal-200 bg-royal-50 text-royal-900 font-semibold'
                  } else if (hasTasks) {
                    cellStyle = 'border-emerald-200 bg-emerald-50 text-emerald-900 font-semibold'
                  }

                  return (
                    <button
                      key={dateKey}
                      type="button"
                      onClick={() => {
                        setSelectedDay(dateKey)
                        setDueDate(dateKey)
                        setTaskModalOpen(true)
                      }}
                      title={
                        hasTasks
                          ? `${dayTasks.length} task(s) — click to view or add`
                          : 'Click to add a revision task'
                      }
                      className={`relative flex h-11 flex-col items-center justify-center rounded-lg border text-xs transition-all ${cellStyle} ${
                        isSelected ? 'ring-2 ring-royal-600 ring-offset-1' : ''
                      } ${isToday && !isSelected && !isExamDay ? 'ring-1 ring-navy-900/40' : ''}`}
                    >
                      <span>{dayNum}</span>
                      {hasTasks && (
                        <div className="mt-0.5 flex items-center gap-0.5">
                          {dayTasks.slice(0, 3).map((t) => (
                            <span
                              key={t.id}
                              className={`h-1.5 w-1.5 rounded-full ${
                                isExamDay
                                  ? 'bg-white'
                                  : t.completed
                                  ? 'bg-emerald-500'
                                  : t.priority === 'high'
                                  ? 'bg-red-500'
                                  : 'bg-royal-600'
                              }`}
                            />
                          ))}
                        </div>
                      )}
                    </button>
                  )
                })}
              </div>
            </div>

            {/* Legend */}
            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3 text-[11px] text-slate-500">
              <div className="flex flex-wrap items-center gap-3.5">
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2.5 w-2.5 rounded-full bg-red-500" />
                  High priority
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2.5 w-2.5 rounded-full bg-royal-600" />
                  Scheduled
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2.5 w-2.5 rounded-full bg-emerald-500" />
                  Completed
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <span className="h-2.5 w-2.5 rounded-full bg-navy-900" />
                  Exam date
                </span>
              </div>
              <span className="text-[11px] text-slate-400">Click any date to add a task</span>
            </div>
          </div>
        </div>

        {/* Study Checklist */}
        <div className="lg:col-span-5">
          <div className="surface-card overflow-hidden">
            <div className="border-b border-slate-100 px-5 py-3.5">
              <h3 className="text-sm font-semibold text-navy-900">Study Checklist</h3>
            </div>
            {data.tasks.length === 0 ? (
              <div className="p-6 text-center text-sm text-slate-500">No study tasks yet. Click any date on the calendar to add your first revision goal.</div>
            ) : (
              <ul className="divide-y divide-slate-100">
                {data.tasks.map((t) => (
                  <li
                    key={t.id}
                    className="flex items-center justify-between gap-3 px-5 py-3.5 hover:bg-slate-50/60"
                  >
                    <button
                      onClick={() => toggleTask(t.id, t.completed)}
                      className="flex min-w-0 flex-1 items-center gap-3 text-left"
                    >
                      {t.completed ? (
                        <CheckCircle2 className="h-5 w-5 shrink-0 text-emerald-600" />
                      ) : (
                        <Circle className="h-5 w-5 shrink-0 text-slate-300" />
                      )}
                      <div className="min-w-0">
                        <p
                          className={`truncate text-sm font-medium ${
                            t.completed ? 'text-slate-400 line-through' : 'text-navy-900'
                          }`}
                        >
                          {t.title}
                        </p>
                        <p className="text-xs text-slate-500">
                          {t.subject}
                          {t.due_date ? ` · Due ${t.due_date}` : ''}
                        </p>
                      </div>
                    </button>
                    <div className="flex items-center gap-2">
                      {prioBadge(t.priority)}
                      <button
                        onClick={() => deleteTask(t.id)}
                        className="rounded p-1 text-slate-400 hover:bg-red-50 hover:text-red-600"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>

      {/* Add Revision Task Pop-up Modal */}
      <Modal
        open={taskModalOpen}
        onClose={() => setTaskModalOpen(false)}
        title="Add Revision Task"
        subtitle={`Selected date: ${selectedDay}${data.exam_date === selectedDay ? ' (Exam Day)' : ''}`}
        maxWidth="max-w-lg"
      >
        <div className="space-y-5">
          <form onSubmit={handleAddTask} className="space-y-3.5">
            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-700">Task Title</label>
              <input
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="e.g., Revise Normalization 1NF-BCNF"
                className="input-field"
                required
                autoFocus
              />
            </div>

            <div className="grid gap-3 sm:grid-cols-2">
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-slate-700">Subject</label>
                <input
                  type="text"
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  placeholder="e.g., Database Systems"
                  className="input-field"
                />
              </div>
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-slate-700">Priority</label>
                <select
                  value={priority}
                  onChange={(e) => setPriority(e.target.value)}
                  className="input-field"
                >
                  <option value="high">High Priority</option>
                  <option value="medium">Medium</option>
                  <option value="low">Low</option>
                </select>
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-700">Due Date</label>
              <input
                type="date"
                value={dueDate}
                onChange={(e) => {
                  setDueDate(e.target.value)
                  if (e.target.value) setSelectedDay(e.target.value)
                }}
                className="input-field"
              />
            </div>

            <div className="flex justify-end gap-2 pt-1">
              <button
                type="button"
                onClick={() => setTaskModalOpen(false)}
                className="btn-secondary"
              >
                Cancel
              </button>
              <button type="submit" disabled={adding} className="btn-primary">
                {adding ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
                Add Revision Task
              </button>
            </div>
          </form>
        </div>
      </Modal>
    </div>
  )
}
