import { Link } from 'react-router-dom'
import {
  ArrowRight,
  BookOpenCheck,
  BrainCircuit,
  CheckCircle2,
  Cpu,
  Database,
  FileSearch,
  FileText,
  FileUp,
  HelpCircle,
  Layers,
  MessageSquareText,
  ShieldCheck,
  Sparkles,
  Upload,
} from 'lucide-react'
import { Logo } from '../components/ui/Logo'
import { useAuth } from '../context/AuthContext'

const FEATURES = [
  {
    icon: MessageSquareText,
    title: 'AI Study Assistant',
    description:
      'Ask natural-language questions across your notes and textbooks. Receive structured answers with exact document names and page citations.',
  },
  {
    icon: FileUp,
    title: 'PDF / PPT / DOCX Upload',
    description:
      'Drag and drop lecture slides, handouts, and syllabus documents. Every file is parsed page-by-page and indexed automatically into vector storage.',
  },
  {
    icon: FileText,
    title: 'Smart Summarization',
    description:
      'Convert lengthy chapters into crisp short overviews or detailed structured study guides complete with headings, bullet points, and downloads.',
  },
  {
    icon: HelpCircle,
    title: 'Important Question Generator',
    description:
      'Generate exam-oriented 2-mark, 5-mark, and 10-mark questions organized by topic, difficulty level, and answer outlines.',
  },
  {
    icon: BrainCircuit,
    title: 'AI Quiz Generator',
    description:
      'Practice with auto-generated MCQs featuring four options, instant grading, detailed source explanations, and score tracking.',
  },
  {
    icon: BookOpenCheck,
    title: 'Exam Preparation',
    description:
      'Monitor readiness scores, identify weak topics from quiz performance, and manage a focused revision checklist ahead of exams.',
  },
]

const STEPS = [
  {
    step: '01',
    title: 'Upload Study Materials',
    description: 'Drop your PDFs, Word documents, or PowerPoint decks into your personal library.',
    icon: Upload,
  },
  {
    step: '02',
    title: 'Chunk & Vector Index',
    description: 'FastAPI extracts page-level text, splits semantic chunks, and builds a persistent FAISS index.',
    icon: Database,
  },
  {
    step: '03',
    title: 'Retrieve & Ground Answers',
    description: 'Hybrid RAG retrieves the most relevant passages to ground every chat response with citations.',
    icon: FileSearch,
  },
  {
    step: '04',
    title: 'Master Your Exams',
    description: 'Turn verified knowledge into summaries, mark-wise questions, quizzes, and study plans.',
    icon: CheckCircle2,
  },
]

const TECH_STACK = [
  { name: 'React.js & TypeScript', role: 'Modular Frontend UI' },
  { name: 'Tailwind CSS', role: 'Clean SaaS Design System' },
  { name: 'Python & FastAPI', role: 'High-Speed REST Backend' },
  { name: 'FAISS / ChromaDB Ready', role: 'Vector Similarity Search' },
  { name: 'LLM & Embeddings', role: 'OpenAI / Gemini / Local Hybrid' },
  { name: 'SQLAlchemy & PostgreSQL', role: 'Supabase-Ready Persistence' },
]

export function LandingPage() {
  const { user } = useAuth()

  return (
    <div id="home" className="min-h-screen bg-white text-slate-900">
      {/* Navbar */}
      <header className="sticky top-0 z-40 border-b border-slate-200/80 bg-white/90 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <a href="#home" aria-label="EduGuide AI Home">
            <Logo />
          </a>

          <nav className="hidden items-center gap-8 md:flex">
            <a href="#home" className="text-sm font-medium text-slate-600 transition-colors hover:text-navy-900">
              Home
            </a>
            <a href="#features" className="text-sm font-medium text-slate-600 transition-colors hover:text-navy-900">
              Features
            </a>
            <a href="#how-it-works" className="text-sm font-medium text-slate-600 transition-colors hover:text-navy-900">
              How It Works
            </a>
            <a href="#about" className="text-sm font-medium text-slate-600 transition-colors hover:text-navy-900">
              About
            </a>
          </nav>

          <div className="flex items-center gap-3">
            {user ? (
              <Link to="/dashboard" className="btn-primary">
                Open Dashboard
                <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="rounded-lg px-3.5 py-2 text-sm font-medium text-slate-700 transition-colors hover:bg-slate-100 hover:text-navy-900"
                >
                  Login
                </Link>
                <Link to="/register" className="btn-primary">
                  Get Started
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden border-b border-slate-100 bg-white pt-16 pb-20 lg:pt-20 lg:pb-24">
        <div className="pointer-events-none absolute inset-x-0 top-0 h-[420px] bg-[radial-gradient(ellipse_at_top,rgba(37,99,235,0.06),transparent_65%)]" />
        <div className="relative mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-3xl text-center">
            <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-royal-200 bg-royal-50 px-3.5 py-1 text-xs font-semibold text-royal-700">
              <Sparkles className="h-3.5 w-3.5" />
              Powered by Retrieval-Augmented Generation (RAG) &amp; Agentic AI
            </div>

            <h1 className="text-4xl font-extrabold tracking-tight text-navy-900 sm:text-5xl lg:text-[54px] lg:leading-[1.12]">
              Learn Smarter. Understand Better.{' '}
              <span className="text-royal-600">Achieve More.</span>
            </h1>

            <p className="mx-auto mt-5 max-w-2xl text-base leading-relaxed text-slate-600 sm:text-lg">
              EduGuide AI transforms your PDFs, lecture slides, and Word notes into an intelligent, citation-backed learning workspace. Ask questions, generate summaries, prepare mark-wise exam questions, and test mastery with interactive quizzes.
            </p>

            <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
              <Link to={user ? '/dashboard' : '/register'} className="btn-primary w-full px-6 py-3 text-sm sm:w-auto">
                Get Started Free
                <ArrowRight className="h-4 w-4" />
              </Link>
              <a href="#features" className="btn-secondary w-full px-6 py-3 text-sm sm:w-auto">
                Explore Features
              </a>
            </div>
          </div>

          {/* Modern Dashboard Preview */}
          <div className="mx-auto mt-14 max-w-5xl">
            <div className="overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-soft">
              {/* Top Window Bar */}
              <div className="flex items-center justify-between border-b border-slate-200 bg-slate-50 px-4 py-2.5">
                <div className="flex items-center gap-2">
                  <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
                  <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
                  <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
                </div>
                <div className="rounded-md border border-slate-200 bg-white px-4 py-0.5 text-[11px] font-medium text-slate-500">
                  app.eduguide.ai / workspace
                </div>
                <span className="text-[11px] font-medium text-emerald-600">● Live RAG Engine</span>
              </div>

              {/* Preview Inner Layout */}
              <div className="grid grid-cols-12 bg-slate-50/70">
                {/* Mini Sidebar */}
                <div className="col-span-3 hidden border-r border-slate-200 bg-navy-900 p-4 text-slate-300 md:block">
                  <div className="mb-5 flex items-center gap-2 text-xs font-bold text-white">
                    <div className="flex h-6 w-6 items-center justify-center rounded bg-royal-600 text-[10px]">E</div>
                    EduGuide AI
                  </div>
                  <div className="space-y-1.5 text-xs">
                    {[
                      { label: 'Dashboard', active: false },
                      { label: 'My Documents', active: false },
                      { label: 'AI Chat Assistant', active: true },
                      { label: 'Summarizer', active: false },
                      { label: 'Question Generator', active: false },
                      { label: 'Quiz Generator', active: false },
                    ].map((it) => (
                      <div
                        key={it.label}
                        className={`rounded-md px-2.5 py-1.5 font-medium ${
                          it.active ? 'bg-royal-600 text-white' : 'text-slate-400'
                        }`}
                      >
                        {it.label}
                      </div>
                    ))}
                  </div>
                </div>

                {/* Main Workspace Mock */}
                <div className="col-span-12 space-y-4 p-5 md:col-span-9">
                  <div className="grid grid-cols-3 gap-3">
                    {[
                      { label: 'Indexed Documents', value: '3 Files', sub: '10 pages • FAISS' },
                      { label: 'Quiz Mastery', value: '82%', sub: 'Trending up' },
                      { label: 'Exam Readiness', value: 'High', sub: '4 tasks remaining' },
                    ].map((kpi) => (
                      <div key={kpi.label} className="rounded-lg border border-slate-200 bg-white p-3">
                        <p className="text-[11px] font-medium text-slate-500">{kpi.label}</p>
                        <p className="mt-1 text-lg font-bold text-navy-900">{kpi.value}</p>
                        <p className="text-[10px] text-royal-600">{kpi.sub}</p>
                      </div>
                    ))}
                  </div>

                  {/* Preview Chat Card */}
                  <div className="rounded-xl border border-slate-200 bg-white p-4">
                    <div className="flex justify-end">
                      <div className="max-w-md rounded-xl rounded-br-sm bg-navy-900 px-3.5 py-2 text-xs text-white">
                        How does L1 regularization differ from L2 regularization?
                      </div>
                    </div>
                    <div className="mt-3 flex items-start gap-2.5">
                      <div className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-royal-50 text-royal-600">
                        <Sparkles className="h-3.5 w-3.5" />
                      </div>
                      <div className="flex-1 rounded-xl border border-slate-100 bg-slate-50 p-3 text-xs leading-relaxed text-slate-700">
                        <p>
                          <strong className="text-navy-900">L1 Regularization (Lasso)</strong> encourages sparsity by driving weak feature weights to zero, whereas <strong className="text-navy-900">L2 Regularization (Ridge)</strong> shrinks weights smoothly toward zero without eliminating them.
                        </p>
                        <div className="mt-2.5 flex flex-wrap gap-2">
                          <span className="inline-flex items-center gap-1 rounded border border-royal-200 bg-white px-2 py-0.5 text-[10px] font-medium text-royal-700">
                            <FileText className="h-3 w-3" />
                            Introduction_to_Machine_Learning.pdf · p. 2
                          </span>
                          <span className="inline-flex items-center gap-1 rounded border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[10px] font-medium text-emerald-700">
                            94% match
                          </span>
                        </div>
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Features Section */}
      <section id="features" className="bg-slate-50/70 py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <p className="text-xs font-semibold uppercase tracking-wider text-royal-600">Platform Capabilities</p>
            <h2 className="mt-2 text-3xl font-bold tracking-tight text-navy-900">
              Everything You Need to Study Effectively
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-slate-600 sm:text-base">
              Six tightly integrated AI modules built around your own course material — eliminating hallucinations and keeping every answer verifiable.
            </p>
          </div>

          <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f) => {
              const Icon = f.icon
              return (
                <div
                  key={f.title}
                  className="surface-card group p-6 transition-all duration-150 hover:border-royal-200 hover:shadow-cardHover"
                >
                  <div className="mb-4 flex h-11 w-11 items-center justify-center rounded-xl bg-royal-50 text-royal-600 ring-1 ring-royal-100 transition-colors group-hover:bg-royal-600 group-hover:text-white">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="text-base font-semibold text-navy-900">{f.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-slate-600">{f.description}</p>
                </div>
              )
            })}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="border-y border-slate-100 bg-white py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <p className="text-xs font-semibold uppercase tracking-wider text-royal-600">How It Works</p>
            <h2 className="mt-2 text-3xl font-bold tracking-tight text-navy-900">
              From Raw Notes to Exam Mastery in Four Steps
            </h2>
          </div>

          <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {STEPS.map((s) => {
              const Icon = s.icon
              return (
                <div key={s.step} className="relative rounded-xl border border-slate-200 bg-white p-6">
                  <div className="mb-4 flex items-center justify-between">
                    <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-navy-900 text-white">
                      <Icon className="h-5 w-5" />
                    </div>
                    <span className="text-xs font-bold text-slate-300">{s.step}</span>
                  </div>
                  <h3 className="text-sm font-semibold text-navy-900">{s.title}</h3>
                  <p className="mt-1.5 text-sm leading-relaxed text-slate-600">{s.description}</p>
                </div>
              )
            })}
          </div>
        </div>
      </section>

      {/* About: RAG & Agentic AI */}
      <section id="about" className="bg-slate-50/70 py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="grid items-start gap-12 lg:grid-cols-2">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-royal-600">About EduGuide AI</p>
              <h2 className="mt-2 text-3xl font-bold tracking-tight text-navy-900">
                Built on Grounded RAG &amp; Agentic AI Architecture
              </h2>
              <p className="mt-4 text-sm leading-relaxed text-slate-600 sm:text-base">
                Generic chatbots often guess or drift outside your syllabus. EduGuide AI solves this by pairing <strong className="text-navy-900">Retrieval-Augmented Generation (RAG)</strong> with task-focused <strong className="text-navy-900">Agentic AI workflows</strong> tailored specifically for university students.
              </p>

              <div className="mt-6 space-y-4">
                <div className="surface-card flex gap-4 p-4">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-royal-50 text-royal-600">
                    <Layers className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-semibold text-navy-900">Retrieval-Augmented Generation (RAG)</h3>
                    <p className="mt-1 text-sm text-slate-600">
                      Every uploaded PDF, DOCX, and PPTX is segmented with page metadata, vectorized using normalized embeddings, and indexed in FAISS. At query time, top-ranked passages ground responses with verifiable citations.
                    </p>
                  </div>
                </div>

                <div className="surface-card flex gap-4 p-4">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-navy-50 text-navy-800">
                    <Cpu className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-semibold text-navy-900">Agentic AI Study Workflows</h3>
                    <p className="mt-1 text-sm text-slate-600">
                      Specialized pipelines orchestrate summarization, 2/5/10-mark question design, MCQ generation with distractors, and adaptive exam readiness analytics driven by your real quiz accuracy.
                    </p>
                  </div>
                </div>

                <div className="surface-card flex gap-4 p-4">
                  <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-emerald-50 text-emerald-700">
                    <ShieldCheck className="h-5 w-5" />
                  </div>
                  <div>
                    <h3 className="text-sm font-semibold text-navy-900">Privacy-First &amp; Flexible LLM Support</h3>
                    <p className="mt-1 text-sm text-slate-600">
                      Works immediately offline with our built-in local hybrid RAG engine — or seamlessly connects to your own OpenAI or Gemini API key inside Settings whenever you choose.
                    </p>
                  </div>
                </div>
              </div>
            </div>

            <div className="surface-card p-6 lg:p-8">
              <h3 className="text-base font-semibold text-navy-900">Technology Stack</h3>
              <p className="mt-1 text-sm text-slate-500">
                Clean, production-oriented architecture engineered for reliability and speed.
              </p>

              <div className="mt-6 grid gap-3 sm:grid-cols-2">
                {TECH_STACK.map((t) => (
                  <div
                    key={t.name}
                    className="rounded-lg border border-slate-200 bg-slate-50/70 px-4 py-3"
                  >
                    <p className="text-sm font-semibold text-navy-900">{t.name}</p>
                    <p className="mt-0.5 text-xs text-slate-500">{t.role}</p>
                  </div>
                ))}
              </div>

              <div className="mt-6 rounded-xl bg-navy-900 p-5 text-white">
                <h4 className="text-sm font-semibold">Ready to explore the live platform?</h4>
                <p className="mt-1 text-xs leading-relaxed text-slate-300">
                  Create a free student account or sign in with the preloaded demo workspace containing real ML, DBMS, and OS study documents.
                </p>
                <div className="mt-4 flex flex-wrap gap-2.5">
                  <Link to="/register" className="btn-primary px-4 py-2 text-xs">
                    Create Student Account
                  </Link>
                  <Link
                    to="/login"
                    className="inline-flex items-center rounded-lg border border-white/20 px-4 py-2 text-xs font-medium text-white transition-colors hover:bg-white/10"
                  >
                    Try Demo Login
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-slate-200 bg-white py-10">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 sm:flex-row sm:px-6 lg:px-8">
          <Logo />
          <p className="text-xs text-slate-500">
            © {new Date().getFullYear()} EduGuide AI — Smart Learning Assistant. Built for focused academic success.
          </p>
          <div className="flex items-center gap-5 text-xs font-medium text-slate-600">
            <a href="#features" className="hover:text-navy-900">Features</a>
            <a href="#how-it-works" className="hover:text-navy-900">How It Works</a>
            <a href="#about" className="hover:text-navy-900">About</a>
            <Link to="/login" className="hover:text-navy-900">Login</Link>
          </div>
        </div>
      </footer>
    </div>
  )
}
