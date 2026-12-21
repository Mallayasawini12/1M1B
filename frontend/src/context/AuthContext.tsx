import React, { createContext, useCallback, useContext, useEffect, useState } from 'react'
import { api, getToken, setToken } from '../lib/api'
import type { User } from '../types'

interface AuthContextValue {
  user: User | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (payload: {
    full_name: string
    email: string
    password: string
    major: string
    year_of_study: string
  }) => Promise<void>
  logout: () => void
  refreshUser: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)

  const logout = useCallback(() => {
    setToken(null)
    setUser(null)
  }, [])

  const refreshUser = useCallback(async () => {
    const token = getToken()
    if (!token) {
      setUser(null)
      setLoading(false)
      return
    }
    try {
      const profile = await api.me()
      setUser(profile)
    } catch {
      setToken(null)
      setUser(null)
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    refreshUser()
    const handler = () => logout()
    window.addEventListener('eduguide:unauthorized', handler)
    return () => window.removeEventListener('eduguide:unauthorized', handler)
  }, [refreshUser, logout])

  const login = async (email: string, password: string) => {
    const res = await api.login({ email, password })
    setToken(res.access_token)
    setUser(res.user)
  }

  const register = async (payload: {
    full_name: string
    email: string
    password: string
    major: string
    year_of_study: string
  }) => {
    const res = await api.register(payload)
    setToken(res.access_token)
    setUser(res.user)
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, refreshUser }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
