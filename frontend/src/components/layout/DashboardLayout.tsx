import { useEffect, useRef, useState } from 'react'
import { NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  BookOpenCheck,
  BrainCircuit,
  Briefcase,
  FileText,
  FolderOpen,
  HelpCircle,
  LayoutDashboard,
  LogOut,
  Menu,
  MessageSquareText,
  Settings,
  X,
} from 'lucide-react'
import { useAuth } from '../../context/AuthContext'
import { api, getToken } from '../../lib/api'
import { Logo } from '../ui/Logo'

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/documents', label: 'My Documents', icon: FolderOpen },
  { to: '/chat', label: 'AI Chat Assistant', icon: MessageSquareText },
  { to: '/summarizer', label: 'Summarizer', icon: FileText },
  { to: '/questions', label: 'Question Generator', icon: HelpCircle },
  { to: '/quiz', label: 'Quiz Generator', icon: BrainCircuit },
  { to: '/exam-prep', label: 'Exam Preparation', icon: BookOpenCheck },
  { to: '/placement', label: 'Placement Prep', icon: Briefcase },
  { to: '/settings', label: 'Settings', icon: Settings },
]

function pathToModule(pathname: string): string {
  if (pathname.startsWith('/quiz')) return 'quiz'
  if (pathname.startsWith('/summarizer')) return 'summarizer'
  if (pathname.startsWith('/chat')) return 'chat'
  if (pathname.startsWith('/questions')) return 'questions'
  if (pathname.startsWith('/exam-prep')) return 'exam_prep'
  if (pathname.startsWith('/placement')) return 'placement'
  if (pathname.startsWith('/documents')) return 'documents'
  return 'dashboard'
}

export function DashboardLayout() {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [sidebarOpen, setSidebarOpen] = useState(false)
  const pendingSecondsRef = useRef(0)
  const activeModuleRef = useRef(pathToModule(location.pathname))
  const flushingRef = useRef(false)
  const lastAttemptRef = useRef(0)

  // Flush accumulated seconds under the previous module when switching pages
  useEffect(() => {
    const nextModule = pathToModule(location.pathname)
    const prevModule = activeModuleRef.current
    if (nextModule !== prevModule) {
      const secs = pendingSecondsRef.current
      if (secs > 0) {
        pendingSecondsRef.current = 0
        const token = getToken()
        if (token) {
          fetch('/api/dashboard/study-time', {
            method: 'POST',
            headers: {
              'Content-Type': 'application/json',
              Authorization: `Bearer ${token}`,
            },
            body: JSON.stringify({ seconds: Math.min(secs, 300), module: prevModule }),
            keepalive: true,
          }).catch(() => {})
        }
      }
      activeModuleRef.current = nextModule
    }
  }, [location.pathname])

  // Track real active study time per module while the tab is visible and persist every 30s
  useEffect(() => {
    const flush = (useKeepalive = false) => {
      const secs = pendingSecondsRef.current
      if (secs <= 0 || flushingRef.current) return
      const now = Date.now()
      if (!useKeepalive && now - lastAttemptRef.current < 15000) return
      lastAttemptRef.current = now
      pendingSecondsRef.current = 0
      const mod = activeModuleRef.current
      const token = getToken()
      if (!token) return
      if (useKeepalive) {
        fetch('/api/dashboard/study-time', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${token}`,
          },
          body: JSON.stringify({ seconds: Math.min(secs, 300), module: mod }),
          keepalive: true,
        }).catch(() => {})
      } else {
        flushingRef.current = true
        api
          .recordStudyTime(Math.min(secs, 300), mod)
          .catch(() => {
            pendingSecondsRef.current = Math.min(pendingSecondsRef.current + secs, 300)
          })
          .finally(() => {
            flushingRef.current = false
          })
      }
    }

    const tick = setInterval(() => {
      if (document.visibilityState === 'visible') {
        pendingSecondsRef.current = Math.min(pendingSecondsRef.current + 1, 300)
        if (pendingSecondsRef.current >= 30) {
          flush(false)
        }
      }
    }, 1000)

    const onVisibility = () => {
      if (document.visibilityState === 'hidden') flush(true)
    }
    const onPageHide = () => flush(true)

    document.addEventListener('visibilitychange', onVisibility)
    window.addEventListener('pagehide', onPageHide)
    return () => {
      clearInterval(tick)
      document.removeEventListener('visibilitychange', onVisibility)
      window.removeEventListener('pagehide', onPageHide)
      flush(true)
    }
  }, [])

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  const currentItem = NAV_ITEMS.find((item) => location.pathname.startsWith(item.to))

  const initials = (user?.full_name || 'S')
    .split(' ')
    .map((p) => p[0])
    .slice(0, 2)
    .join('')
    .toUpperCase()

  const SidebarContent = (
    <div className="flex h-full flex-col bg-navy-900 text-slate-300">
      <div className="flex h-16 items-center justify-between border-b border-white/10 px-5">
        <button onClick={() => navigate('/dashboard')} className="text-left">
          <Logo dark />
        </button>
        <button
          className="rounded-lg p-1.5 text-slate-400 hover:bg-white/10 hover:text-white lg:hidden"
          onClick={() => setSidebarOpen(false)}
          aria-label="Close menu"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
        <p className="mb-2 px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400/80">
          Workspace
        </p>
        {NAV_ITEMS.slice(0, 8).map((item) => {
          const Icon = item.icon
          return (
            <NavLink
              key={item.to}
              to={item.to}
              onClick={() => setSidebarOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all ${
                  isActive
                    ? 'bg-royal-600 text-white shadow-sm'
                    : 'text-slate-300 hover:bg-white/8 hover:text-white'
                }`
              }
            >
              <Icon className="h-[18px] w-[18px] shrink-0" />
              <span className="truncate">{item.label}</span>
            </NavLink>
          )
        })}

        <div className="my-4 border-t border-white/10" />
        <p className="mb-2 px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400/80">
          Account
        </p>
        <NavLink
          to="/settings"
          onClick={() => setSidebarOpen(false)}
          className={({ isActive }) =>
            `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-all ${
              isActive
                ? 'bg-royal-600 text-white shadow-sm'
                : 'text-slate-300 hover:bg-white/8 hover:text-white'
            }`
          }
        >
          <Settings className="h-[18px] w-[18px] shrink-0" />
          <span>Settings</span>
        </NavLink>
        <button
          onClick={handleLogout}
          className="flex w-full items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium text-slate-300 transition-colors hover:bg-red-500/15 hover:text-red-200"
        >
          <LogOut className="h-[18px] w-[18px] shrink-0" />
          <span>Logout</span>
        </button>
      </nav>

      <div className="border-t border-white/10 p-4">
        <div className="flex items-center gap-3 rounded-xl bg-white/5 px-3 py-2.5">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center overflow-hidden rounded-full bg-royal-600 text-xs font-bold text-white ring-1 ring-white/20">
            {user?.avatar_url ? (
              <img
                src={user.avatar_url}
                alt={user.full_name}
                className="h-full w-full object-cover"
              />
            ) : (
              initials
            )}
          </div>
          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold text-white">{user?.full_name}</p>
            <p className="truncate text-xs text-slate-400">{user?.major || 'Student'}</p>
          </div>
        </div>
      </div>
    </div>
  )

  return (
    <div className="flex h-screen overflow-hidden bg-slate-50">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 lg:block">{SidebarContent}</aside>

      {/* Mobile Drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="animate-fade-in absolute inset-0 bg-navy-950/50 backdrop-blur-[2px]"
            onClick={() => setSidebarOpen(false)}
          />
          <aside className="animate-drawer-in relative z-10 h-full w-64 shadow-2xl">{SidebarContent}</aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex h-16 shrink-0 items-center justify-between border-b border-slate-200 bg-white px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <h1 className="text-base font-semibold text-navy-900 sm:text-lg">
                {currentItem?.label || 'EduGuide AI'}
              </h1>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <NavLink
              to="/"
              className="hidden rounded-lg px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-100 hover:text-navy-900 sm:inline-flex"
            >
              Home
            </NavLink>
          </div>
        </header>

        <main className="flex-1 overflow-y-auto bg-gradient-to-br from-slate-50 via-white to-royal-50/20">
          <div key={location.pathname} className="animate-page-enter mx-auto w-full max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  )
}
