import type {
  AuthResponse,
  Conversation,
  ConversationDetail,
  DashboardStats,
  DocumentDetail,
  ExamPrepData,
  HRInterviewQuestion,
  PlacementChecklistItem,
  PlacementOverview,
  QuestionBank,
  Quiz,
  ResumeInterviewResult,
  StudyDocument,
  StudyTask,
  SummaryItem,
  TechnicalInterviewQuestion,
  User,
  UserSettingsData,
  AptitudeBatchResponse,
  AptitudeQuestion,
  AptitudeSubmitResult,
} from '../types'

const TOKEN_KEY = 'eduguide_token'

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY)
}

export function setToken(token: string | null) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token)
  } else {
    localStorage.removeItem(TOKEN_KEY)
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken()
  const headers = new Headers(options.headers || {})

  if (token) {
    headers.set('Authorization', `Bearer ${token}`)
  }
  if (!(options.body instanceof FormData) && options.body && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json')
  }

  const res = await fetch(`/api${path}`, { ...options, headers })
  if (res.status === 401 && !path.startsWith('/auth/login') && !path.startsWith('/auth/register')) {
    setToken(null)
    window.dispatchEvent(new Event('eduguide:unauthorized'))
  }

  if (!res.ok) {
    let message = `Request failed (${res.status})`
    try {
      const data = await res.json()
      if (data?.detail) {
        message = typeof data.detail === 'string' ? data.detail : JSON.stringify(data.detail)
      }
    } catch {
      // ignore json parse error
    }
    throw new Error(message)
  }

  return res.json() as Promise<T>
}

export const api = {
  // Health
  health: () => request<{ status: string; indexed_chunks: number; vector_store: string; database: string }>('/health'),

  // Auth
  register: (payload: { full_name: string; email: string; password: string; major: string; year_of_study: string }) =>
    request<AuthResponse>('/auth/register', { method: 'POST', body: JSON.stringify(payload) }),
  login: (payload: { email: string; password: string }) =>
    request<AuthResponse>('/auth/login', { method: 'POST', body: JSON.stringify(payload) }),
  me: () => request<User>('/auth/me'),
  updateProfile: (payload: Partial<Pick<User, 'full_name' | 'email' | 'major' | 'year_of_study'>>) =>
    request<User>('/auth/profile', { method: 'PUT', body: JSON.stringify(payload) }),
  uploadAvatar: (file: File) => {
    const fd = new FormData()
    fd.append('file', file)
    return request<User>('/auth/avatar', { method: 'POST', body: fd })
  },
  deleteAvatar: () => request<User>('/auth/avatar', { method: 'DELETE' }),

  // Dashboard
  getDashboardStats: () => request<DashboardStats>('/dashboard/stats'),
  recordStudyTime: (seconds: number, module = 'dashboard') =>
    request<{ total_study_seconds: number; module: string }>('/dashboard/study-time', {
      method: 'POST',
      body: JSON.stringify({ seconds, module }),
    }),

  // Documents
  listDocuments: (q?: string, fileType?: string) => {
    const params = new URLSearchParams()
    if (q) params.set('q', q)
    if (fileType && fileType !== 'all') params.set('file_type', fileType)
    const qs = params.toString()
    return request<StudyDocument[]>(`/documents${qs ? `?${qs}` : ''}`)
  },
  uploadDocument: (file: File, subject = 'General Studies') => {
    const fd = new FormData()
    fd.append('file', file)
    fd.append('subject', subject)
    return request<StudyDocument>('/documents/upload', { method: 'POST', body: fd })
  },
  createTextDocument: (payload: { title: string; content: string; subject?: string }) =>
    request<StudyDocument>('/documents/text', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  loadSampleDocuments: () => request<StudyDocument[]>('/documents/load-samples', { method: 'POST' }),
  getDocumentDetail: (id: number) => request<DocumentDetail>(`/documents/${id}`),
  downloadDocument: async (id: number, filename: string) => {
    const token = getToken()
    const res = await fetch(`/api/documents/${id}/file`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
    if (!res.ok) throw new Error('Could not download file.')
    const blob = await res.blob()
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    document.body.appendChild(a)
    a.click()
    a.remove()
    URL.revokeObjectURL(url)
  },
  deleteDocument: (id: number) => request<{ deleted: boolean }>(`/documents/${id}`, { method: 'DELETE' }),

  // Chats
  listConversations: () => request<Conversation[]>('/chats'),
  createConversation: (title = 'New Conversation', document_ids: number[] = []) =>
    request<ConversationDetail>('/chats', {
      method: 'POST',
      body: JSON.stringify({ title, document_ids }),
    }),
  getConversation: (id: number) => request<ConversationDetail>(`/chats/${id}`),
  deleteConversation: (id: number) => request<{ deleted: boolean }>(`/chats/${id}`, { method: 'DELETE' }),
  sendMessage: (convId: number, content: string, document_ids?: number[]) =>
    request<{
      conversation_title: string
      user_message: ConversationDetail['messages'][number]
      assistant_message: ConversationDetail['messages'][number]
    }>(`/chats/${convId}/messages`, {
      method: 'POST',
      body: JSON.stringify({ content, document_ids }),
    }),

  // Summaries
  listSummaries: () => request<SummaryItem[]>('/summaries'),
  generateSummary: (document_ids: number[], mode: 'short' | 'detailed') =>
    request<SummaryItem>('/summaries/generate', {
      method: 'POST',
      body: JSON.stringify({ document_ids, mode }),
    }),
  deleteSummary: (id: number) => request<{ deleted: boolean }>(`/summaries/${id}`, { method: 'DELETE' }),

  // Question Generator
  listQuestionBanks: () => request<QuestionBank[]>('/questions'),
  generateQuestions: (payload: {
    document_id: number
    count_2_mark: number
    count_5_mark: number
    count_10_mark: number
    difficulty: string
  }) =>
    request<QuestionBank>('/questions/generate', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  deleteQuestionBank: (id: number) => request<{ deleted: boolean }>(`/questions/${id}`, { method: 'DELETE' }),

  // Quizzes
  listQuizzes: () => request<Quiz[]>('/quizzes'),
  generateQuiz: (payload: { document_id: number; num_questions: number; difficulty: string }) =>
    request<Quiz>('/quizzes/generate', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getQuiz: (id: number) => request<Quiz>(`/quizzes/${id}`),
  submitQuiz: (id: number, answers: Record<string, number>) =>
    request<Quiz>(`/quizzes/${id}/submit`, {
      method: 'POST',
      body: JSON.stringify({ answers }),
    }),
  deleteQuiz: (id: number) => request<{ deleted: boolean }>(`/quizzes/${id}`, { method: 'DELETE' }),

  // Exam Prep
  getExamPrep: () => request<ExamPrepData>('/exam-prep'),
  createTask: (payload: { title: string; subject: string; due_date: string; priority: string }) =>
    request<StudyTask>('/exam-prep/tasks', { method: 'POST', body: JSON.stringify(payload) }),
  updateTask: (id: number, payload: Partial<Pick<StudyTask, 'title' | 'subject' | 'due_date' | 'priority' | 'completed'>>) =>
    request<StudyTask>(`/exam-prep/tasks/${id}`, { method: 'PATCH', body: JSON.stringify(payload) }),
  deleteTask: (id: number) => request<{ deleted: boolean }>(`/exam-prep/tasks/${id}`, { method: 'DELETE' }),

  // Placement Preparation
  getPlacementOverview: () => request<PlacementOverview>('/placement/overview'),
  getAptitudeQuestions: (category = 'All', difficulty = 'all', count = 8) =>
    request<AptitudeBatchResponse>(
      `/placement/aptitude?category=${encodeURIComponent(category)}&difficulty=${encodeURIComponent(difficulty)}&count=${count}`
    ),
  submitAptitudeTest: (payload: {
    answers: Record<string, number>
    question_ids: string[]
    category: string
  }) =>
    request<AptitudeSubmitResult>('/placement/aptitude/submit', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  getTechnicalBank: () => request<TechnicalInterviewQuestion[]>('/placement/technical'),
  toggleTechnicalMastered: (id: string) =>
    request<{ id: string; mastered: boolean }>(`/placement/technical/${encodeURIComponent(id)}/toggle`, {
      method: 'POST',
    }),
  getHrBank: () => request<HRInterviewQuestion[]>('/placement/hr'),
  saveHrDraft: (id: string, draft_answer: string) =>
    request<{ id: string; draft_answer: string; saved: boolean }>(
      `/placement/hr/${encodeURIComponent(id)}`,
      { method: 'PUT', body: JSON.stringify({ draft_answer }) }
    ),
  addPlacementChecklistItem: (title: string, category: string) =>
    request<PlacementChecklistItem>('/placement/checklist', {
      method: 'POST',
      body: JSON.stringify({ title, category }),
    }),
  togglePlacementChecklistItem: (id: number, completed: boolean) =>
    request<PlacementChecklistItem>(`/placement/checklist/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({ completed }),
    }),
  deletePlacementChecklistItem: (id: number) =>
    request<{ deleted: boolean }>(`/placement/checklist/${id}`, { method: 'DELETE' }),
  generateResumeQuestions: (document_id: number, target_role?: string) =>
    request<ResumeInterviewResult>('/placement/resume-questions', {
      method: 'POST',
      body: JSON.stringify({ document_id, target_role: target_role || undefined }),
    }),

  // Settings
  getSettings: () => request<UserSettingsData>('/settings'),
  updateSettings: (payload: Partial<{
    llm_provider: string
    api_key: string
    model_name: string
    top_k: number
    exam_name: string
    exam_date: string
    daily_goal_minutes: number
  }>) => request<UserSettingsData>('/settings', { method: 'PUT', body: JSON.stringify(payload) }),
}
