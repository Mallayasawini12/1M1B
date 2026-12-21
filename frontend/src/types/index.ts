export interface User {
  id: number
  full_name: string
  email: string
  major: string
  year_of_study: string
  avatar_url?: string
  created_at: string
}

export interface AuthResponse {
  access_token: string
  token_type: string
  user: User
}

export interface StudyDocument {
  id: number
  filename: string
  file_type: 'pdf' | 'docx' | 'pptx' | 'ppt' | string
  file_size: number
  page_count: number
  chunk_count: number
  word_count: number
  status: 'processing' | 'ready' | 'error' | string
  error_message: string
  subject: string
  uploaded_at: string
}

export interface DocumentPage {
  page_number: number
  heading: string
  content: string
}

export interface DocumentDetail extends StudyDocument {
  pages: DocumentPage[]
}

export interface Citation {
  document_id: number
  document_name: string
  page_number: number
  heading: string
  snippet: string
  score: number
}

export interface ChatMessage {
  id: number
  role: 'user' | 'assistant'
  content: string
  citations: Citation[]
  created_at: string
}

export interface Conversation {
  id: number
  title: string
  document_ids: number[]
  message_count: number
  created_at: string
  updated_at: string
}

export interface ConversationDetail extends Conversation {
  messages: ChatMessage[]
}

export interface SummarySection {
  heading: string
  bullets: string[]
  page_reference: string
}

export interface SummaryItem {
  id: number
  title: string
  document_ids: number[]
  document_names: string
  mode: 'short' | 'detailed' | string
  overview: string
  key_takeaways: string[]
  sections: SummarySection[]
  markdown_text: string
  created_at: string
}

export interface ExamQuestion {
  id: string
  marks: number
  question: string
  topic: string
  difficulty: 'easy' | 'medium' | 'hard' | string
  page_reference: string
  answer_outline: string
}

export interface QuestionBank {
  id: number
  document_id: number | null
  document_name: string
  title: string
  questions: ExamQuestion[]
  total_questions: number
  created_at: string
}

export interface QuizQuestion {
  id: string
  question: string
  options: string[]
  topic: string
  difficulty: string
  page_reference: string
  correct_index?: number | null
  explanation?: string | null
  selected_index?: number | null
  is_correct?: boolean | null
}

export interface Quiz {
  id: number
  document_id: number | null
  document_name: string
  title: string
  difficulty: string
  total_questions: number
  score: number | null
  percentage: number | null
  completed_at: string | null
  created_at: string
  questions: QuizQuestion[]
}

export interface StudyTask {
  id: number
  title: string
  subject: string
  due_date: string
  priority: 'high' | 'medium' | 'low' | string
  completed: boolean
  created_at: string
}

export interface DashboardStats {
  document_count: number
  ready_document_count: number
  total_pages: number
  conversation_count: number
  study_time_seconds: number
  study_time_by_module: Record<string, number>
  daily_goal_minutes: number
  summary_count: number
  question_count: number
  quiz_count: number
  avg_quiz_score: number
  pending_tasks: number
  completed_tasks: number
  recent_documents: Array<{
    id: number
    filename: string
    file_type: string
    file_size: number
    page_count: number
    status: string
    error_message?: string
    subject: string
    uploaded_at: string
  }>
  recent_activity: Array<{
    id: number
    action_type: string
    title: string
    detail: string
    created_at: string
  }>
  weekly_activity: Array<{
    day: string
    seconds: number
    minutes: number
    hours: number
  }>
}

export interface ExamPrepData {
  exam_name: string
  exam_date: string
  days_remaining: number | null
  daily_goal_minutes: number
  readiness_score: number
  topic_mastery: Array<{
    topic: string
    correct: number
    total: number
    accuracy: number
    status: string
  }>
  subjects: string[]
  tasks: StudyTask[]
}

export interface UserSettingsData {
  llm_provider: 'local' | 'openai' | 'gemini' | string
  has_api_key: boolean
  api_key_preview: string
  model_name: string
  top_k: number
  exam_name: string
  exam_date: string
  daily_goal_minutes: number
  env_openai_configured: boolean
  env_gemini_configured: boolean
  vector_store_engine: string
  database_engine: string
}

// ---------- Placement Preparation ----------
export interface PlacementChecklistItem {
  id: number
  title: string
  category: string
  completed: boolean
}

export interface PlacementAttempt {
  id: number
  category: string
  score: number
  total_questions: number
  percentage: number
  created_at: string
}

export interface PlacementOverview {
  readiness_score: number
  aptitude_avg: number
  aptitude_attempts_count: number
  tech_mastered: number
  tech_total: number
  hr_drafted: number
  hr_total: number
  checklist_done: number
  checklist_total: number
  checklist: PlacementChecklistItem[]
  recent_attempts: PlacementAttempt[]
}

export interface AptitudeQuestion {
  id: string
  category: string
  difficulty: string
  question: string
  options: string[]
  selected_index?: number | null
  correct_index?: number
  is_correct?: boolean
  explanation?: string
}

export interface AptitudeBatchResponse {
  set_number: number
  total_pool: number
  unseen_remaining: number
  questions: AptitudeQuestion[]
}

export interface AptitudeSubmitResult {
  score: number
  total_questions: number
  percentage: number
  category: string
  results: AptitudeQuestion[]
}

export interface TechnicalInterviewQuestion {
  id: string
  topic: string
  difficulty: string
  question: string
  answer: string
  tip: string
  mastered: boolean
}

export interface HRInterviewQuestion {
  id: string
  category: string
  question: string
  framework: string
  guidance: string
  sample_points: string[]
  draft_answer: string
}

export interface ResumeInterviewResult {
  document_name: string
  detected_role: string
  selected_role: string
  available_roles: string[]
  overall_score: number
  word_count: number
  impact_metrics_count: number
  score_breakdown: Array<{
    label: string
    score: number
    weight: string
  }>
  contact_checks: Record<string, boolean>
  sections_found: string[]
  sections_missing: string[]
  detected_skills: string[]
  matched_core_skills: string[]
  missing_core_skills: string[]
  tips: string[]
  questions: Array<{
    skill: string
    type: string
    question: string
  }>
}
