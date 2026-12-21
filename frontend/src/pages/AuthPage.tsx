import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { AlertCircle, ArrowRight, CheckCircle2, Eye, EyeOff, Loader2, Sparkles } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { Logo } from '../components/ui/Logo'

interface AuthPageProps {
  mode: 'login' | 'register'
}

export function AuthPage({ mode }: AuthPageProps) {
  const isLogin = mode === 'login'
  const navigate = useNavigate()
  const { login, register } = useAuth()
  const { showToast } = useToast()

  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [major, setMajor] = useState('Computer Science')
  const [yearOfStudy, setYearOfStudy] = useState('Undergraduate')
  const [showPassword, setShowPassword] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')

    if (!email.trim() || !password.trim()) {
      setError('Please enter your email address and password.')
      return
    }
    if (!isLogin && fullName.trim().length < 2) {
      setError('Please enter your full name.')
      return
    }
    if (!isLogin && password.length < 6) {
      setError('Password must be at least 6 characters long.')
      return
    }

    setSubmitting(true)
    try {
      if (isLogin) {
        await login(email.trim(), password)
        showToast('Welcome back to EduGuide AI!')
      } else {
        await register({
          full_name: fullName.trim(),
          email: email.trim(),
          password,
          major: major.trim() || 'Computer Science',
          year_of_study: yearOfStudy.trim() || 'Undergraduate',
        })
        showToast('Account created successfully!')
      }
      navigate('/dashboard')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed. Please try again.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleDemoLogin = async () => {
    setError('')
    setEmail('alex@eduguide.ai')
    setPassword('EduGuide123!')
    setSubmitting(true)
    try {
      await login('alex@eduguide.ai', 'EduGuide123!')
      showToast('Signed in to demo student workspace!')
      navigate('/dashboard')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not sign into demo account.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      {/* Left Brand Panel */}
      <div className="hidden flex-col justify-between bg-navy-900 p-10 text-white lg:flex">
        <Link to="/">
          <Logo dark />
        </Link>

        <div className="max-w-md space-y-6">
          <div className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3 py-1 text-xs font-medium text-royal-100">
            <Sparkles className="h-3.5 w-3.5" />
            Citation-Backed Academic Workspace
          </div>
          <h2 className="text-3xl font-bold leading-tight tracking-tight">
            Turn every lecture note and textbook into an interactive tutor.
          </h2>
          <ul className="space-y-3 text-sm text-slate-300">
            {[
              'Upload PDF, DOCX, PPT, and PPTX with instant FAISS indexing',
              'Ask context-aware questions with exact page-level citations',
              'Generate short/detailed summaries and 2/5/10-mark exam questions',
              'Practice auto-graded MCQs with detailed concept explanations',
            ].map((item) => (
              <li key={item} className="flex items-start gap-2.5">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-royal-400" />
                <span>{item}</span>
              </li>
            ))}
          </ul>
        </div>

        <p className="text-xs text-slate-400">
          EduGuide AI — Smart Learning Assistant
        </p>
      </div>

      {/* Right Form Panel */}
      <div className="flex flex-col justify-center bg-white px-6 py-12 sm:px-12 lg:px-16">
        <div className="mx-auto w-full max-w-md">
          <div className="mb-8 lg:hidden">
            <Link to="/">
              <Logo />
            </Link>
          </div>

          <h1 className="text-2xl font-bold tracking-tight text-navy-900">
            {isLogin ? 'Sign in to your account' : 'Create your student account'}
          </h1>
          <p className="mt-1.5 text-sm text-slate-500">
            {isLogin
              ? 'Access your indexed study documents, AI chat, and exam tools.'
              : 'Get started with EduGuide AI in less than a minute.'}
          </p>

          {error && (
            <div className="mt-5 flex items-start gap-2.5 rounded-lg border border-red-200 bg-red-50 px-3.5 py-3 text-sm text-red-700">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            {!isLogin && (
              <div>
                <label className="mb-1.5 block text-xs font-semibold text-slate-700">Full Name</label>
                <input
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="e.g., Priya Patel"
                  className="input-field"
                  required
                />
              </div>
            )}

            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-700">Email Address</label>
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@university.edu"
                className="input-field"
                required
              />
            </div>

            <div>
              <label className="mb-1.5 block text-xs font-semibold text-slate-700">Password</label>
              <div className="relative">
                <input
                  type={showPassword ? 'text' : 'password'}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder={isLogin ? 'Enter your password' : 'Minimum 6 characters'}
                  className="input-field pr-10"
                  required
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                  aria-label="Toggle password visibility"
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
            </div>

            {!isLogin && (
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1.5 block text-xs font-semibold text-slate-700">Major / Branch</label>
                  <input
                    type="text"
                    value={major}
                    onChange={(e) => setMajor(e.target.value)}
                    placeholder="Computer Science"
                    className="input-field"
                  />
                </div>
                <div>
                  <label className="mb-1.5 block text-xs font-semibold text-slate-700">Academic Year</label>
                  <input
                    type="text"
                    value={yearOfStudy}
                    onChange={(e) => setYearOfStudy(e.target.value)}
                    placeholder="Undergraduate"
                    className="input-field"
                  />
                </div>
              </div>
            )}

            <button type="submit" disabled={submitting} className="btn-primary w-full py-2.5">
              {submitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  {isLogin ? 'Signing in...' : 'Creating account...'}
                </>
              ) : (
                <>
                  {isLogin ? 'Sign In' : 'Create Account'}
                  <ArrowRight className="h-4 w-4" />
                </>
              )}
            </button>
          </form>

          <div className="my-5 flex items-center gap-3">
            <div className="h-px flex-1 bg-slate-200" />
            <span className="text-xs font-medium text-slate-400">OR</span>
            <div className="h-px flex-1 bg-slate-200" />
          </div>

          <button
            type="button"
            onClick={handleDemoLogin}
            disabled={submitting}
            className="btn-secondary w-full"
          >
            <Sparkles className="h-4 w-4 text-royal-600" />
            Continue with Demo Student Account
          </button>
          <p className="mt-2 text-center text-[11px] text-slate-400">
            Includes preloaded ML (PDF), DBMS (DOCX), and OS (PPTX) notes.
          </p>

          <p className="mt-6 text-center text-sm text-slate-600">
            {isLogin ? "Don't have an account?" : 'Already have an account?'}{' '}
            <Link
              to={isLogin ? '/register' : '/login'}
              className="font-semibold text-royal-600 hover:text-royal-700"
            >
              {isLogin ? 'Get started' : 'Sign in'}
            </Link>
          </p>
        </div>
      </div>
    </div>
  )
}
