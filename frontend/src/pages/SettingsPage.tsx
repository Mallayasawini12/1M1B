import React, { useEffect, useRef, useState } from 'react'
import { Camera, Database, Loader2, Save, ShieldCheck, Trash2, User as UserIcon } from 'lucide-react'
import { api } from '../lib/api'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import type { UserSettingsData } from '../types'
import { Badge } from '../components/ui/Badge'

export function SettingsPage() {
  const { user, refreshUser } = useAuth()
  const { showToast } = useToast()
  const avatarInputRef = useRef<HTMLInputElement | null>(null)
  const [uploadingAvatar, setUploadingAvatar] = useState(false)

  const [fullName, setFullName] = useState(user?.full_name || '')
  const [major, setMajor] = useState(user?.major || '')
  const [yearOfStudy, setYearOfStudy] = useState(user?.year_of_study || '')

  const [settings, setSettings] = useState<UserSettingsData | null>(null)
  const [provider, setProvider] = useState('local')
  const [apiKey, setApiKey] = useState('')
  const [modelName, setModelName] = useState('')
  const [topK, setTopK] = useState(5)
  const [examName, setExamName] = useState('')
  const [examDate, setExamDate] = useState('')
  const [dailyGoal, setDailyGoal] = useState(90)

  const [loading, setLoading] = useState(true)
  const [savingProfile, setSavingProfile] = useState(false)
  const [savingAi, setSavingAi] = useState(false)

  useEffect(() => {
    api
      .getSettings()
      .then((s) => {
        setSettings(s)
        setProvider(s.llm_provider)
        setModelName(s.model_name)
        setTopK(s.top_k)
        setExamName(s.exam_name)
        setExamDate(s.exam_date)
        setDailyGoal(s.daily_goal_minutes)
      })
      .catch((err) => showToast(err instanceof Error ? err.message : 'Failed to load settings', 'error'))
      .finally(() => setLoading(false))
  }, [showToast])

  const handleAvatarChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return
    if (!file.type.startsWith('image/')) {
      showToast('Please select a PNG, JPG, WEBP, or GIF image.', 'error')
      return
    }
    if (file.size > 5 * 1024 * 1024) {
      showToast('Profile photo must be smaller than 5 MB.', 'error')
      return
    }
    setUploadingAvatar(true)
    try {
      await api.uploadAvatar(file)
      await refreshUser()
      showToast('Profile photo updated!')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to upload photo', 'error')
    } finally {
      setUploadingAvatar(false)
      if (avatarInputRef.current) avatarInputRef.current.value = ''
    }
  }

  const handleRemoveAvatar = async () => {
    setUploadingAvatar(true)
    try {
      await api.deleteAvatar()
      await refreshUser()
      showToast('Profile photo removed')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to remove photo', 'error')
    } finally {
      setUploadingAvatar(false)
    }
  }

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault()
    setSavingProfile(true)
    try {
      await api.updateProfile({ full_name: fullName, major, year_of_study: yearOfStudy })
      await refreshUser()
      showToast('Profile updated')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to update profile', 'error')
    } finally {
      setSavingProfile(false)
    }
  }

  const saveAiSettings = async (e: React.FormEvent) => {
    e.preventDefault()
    setSavingAi(true)
    try {
      const updated = await api.updateSettings({
        llm_provider: provider,
        api_key: apiKey.trim() ? apiKey.trim() : '__KEEP__',
        model_name: modelName,
        top_k: topK,
        exam_name: examName,
        exam_date: examDate,
        daily_goal_minutes: dailyGoal,
      })
      setSettings(updated)
      setApiKey('')
      showToast('AI & study settings saved')
    } catch (err) {
      showToast(err instanceof Error ? err.message : 'Failed to save settings', 'error')
    } finally {
      setSavingAi(false)
    }
  }

  if (loading) {
    return (
      <div className="flex h-64 items-center justify-center">
        <Loader2 className="h-6 w-6 animate-spin text-royal-600" />
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <h2 className="text-xl font-bold text-navy-900">Settings</h2>
        <p className="mt-1 text-sm text-slate-500">
          Manage your student profile, LLM provider configuration, RAG retrieval settings, and exam target dates.
        </p>
      </div>

      {/* System Status Banner */}
      <div className="surface-card flex flex-wrap items-center justify-between gap-4 bg-slate-50/70 p-5">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-navy-900 text-white">
            <Database className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-semibold text-navy-900">Backend Infrastructure Status</p>
            <p className="text-xs text-slate-500">
              Vector Store: {settings?.vector_store_engine} · Database: {settings?.database_engine}
            </p>
          </div>
        </div>
        <Badge variant="green">
          <ShieldCheck className="h-3.5 w-3.5" />
          Operational
        </Badge>
      </div>

      {/* Profile Form */}
      <form onSubmit={saveProfile} className="surface-card space-y-5 p-6">
        <div className="flex items-center gap-2 border-b border-slate-100 pb-3">
          <UserIcon className="h-4 w-4 text-royal-600" />
          <h3 className="text-sm font-semibold text-navy-900">Student Profile</h3>
        </div>

        {/* Profile Photo Upload */}
        <div className="flex flex-col items-start gap-4 rounded-xl border border-slate-200/80 bg-slate-50/60 p-4 sm:flex-row sm:items-center">
          <div className="relative flex h-20 w-20 shrink-0 items-center justify-center overflow-hidden rounded-full bg-navy-900 text-xl font-bold text-white ring-4 ring-white shadow-sm">
            {user?.avatar_url ? (
              <img
                src={user.avatar_url}
                alt={user.full_name}
                className="h-full w-full object-cover"
              />
            ) : (
              (user?.full_name || 'S')
                .split(' ')
                .map((p) => p[0])
                .slice(0, 2)
                .join('')
                .toUpperCase()
            )}
          </div>
          <div className="flex-1">
            <p className="text-sm font-semibold text-navy-900">Profile Photo</p>
            <p className="mt-0.5 text-xs text-slate-500">
              Upload a square PNG, JPG, WEBP, or GIF image (max 5 MB). Shown in your sidebar and account.
            </p>
            <div className="mt-3 flex flex-wrap items-center gap-2">
              <input
                ref={avatarInputRef}
                type="file"
                accept="image/png,image/jpeg,image/webp,image/gif"
                onChange={handleAvatarChange}
                className="hidden"
              />
              <button
                type="button"
                onClick={() => avatarInputRef.current?.click()}
                disabled={uploadingAvatar}
                className="btn-secondary px-3 py-1.5 text-xs"
              >
                {uploadingAvatar ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Camera className="h-3.5 w-3.5 text-royal-600" />
                )}
                {user?.avatar_url ? 'Change Photo' : 'Upload Photo'}
              </button>
              {user?.avatar_url && (
                <button
                  type="button"
                  onClick={handleRemoveAvatar}
                  disabled={uploadingAvatar}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-red-200 bg-white px-3 py-1.5 text-xs font-medium text-red-600 transition-colors hover:bg-red-50 disabled:opacity-50"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                  Remove
                </button>
              )}
            </div>
          </div>
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">Full Name</label>
            <input
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="input-field"
              required
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">Email Address</label>
            <input type="email" value={user?.email || ''} disabled className="input-field bg-slate-50 text-slate-500" />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">Major / Department</label>
            <input
              type="text"
              value={major}
              onChange={(e) => setMajor(e.target.value)}
              className="input-field"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">Year of Study</label>
            <input
              type="text"
              value={yearOfStudy}
              onChange={(e) => setYearOfStudy(e.target.value)}
              className="input-field"
            />
          </div>
        </div>
        <div className="flex justify-end">
          <button type="submit" disabled={savingProfile} className="btn-navy">
            {savingProfile ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            Save Profile
          </button>
        </div>
      </form>

      {/* Study & Exam Preferences */}
      <form onSubmit={saveAiSettings} className="surface-card space-y-5 p-6">
        <div className="border-b border-slate-100 pb-3">
          <h3 className="text-sm font-semibold text-navy-900">Study &amp; Exam Preferences</h3>
          <p className="mt-0.5 text-xs text-slate-500">
            Configure your target exam name, exam date, and daily study time goal.
          </p>
        </div>

        <div className="grid gap-4 sm:grid-cols-3">
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">Exam Name</label>
            <input
              type="text"
              value={examName}
              onChange={(e) => setExamName(e.target.value)}
              className="input-field"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">Exam Date</label>
            <input
              type="date"
              value={examDate}
              onChange={(e) => setExamDate(e.target.value)}
              className="input-field"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-semibold text-slate-700">Daily Goal (minutes)</label>
            <input
              type="number"
              min={10}
              max={600}
              value={dailyGoal}
              onChange={(e) => setDailyGoal(Number(e.target.value))}
              className="input-field"
            />
          </div>
        </div>

        <div className="flex justify-end">
          <button type="submit" disabled={savingAi} className="btn-primary">
            {savingAi ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            Save Preferences
          </button>
        </div>
      </form>
    </div>
  )
}
