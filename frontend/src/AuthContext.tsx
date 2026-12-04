import { createContext, useContext, useState } from 'react'
import type { ReactNode } from 'react'
import { apiRequest, setApiSession } from './api/client'

export interface AuthUser {
  username: string
  role: 'admin' | 'viewer'
  is_active: boolean
}

interface AuthContextValue {
  user: AuthUser | null
  login: (username: string, password: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null)

  function logout() {
    setApiSession(null)
    setUser(null)
  }

  async function login(username: string, password: string) {
    const response = await apiRequest('/auth/login', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    }, false)
    if (!response.ok) throw new Error('Unable to sign in. Check your credentials and try again.')
    const tokenBody: unknown = await response.json()
    if (!tokenBody || typeof tokenBody !== 'object' || !('access_token' in tokenBody) ||
        typeof tokenBody.access_token !== 'string') throw new Error('Unable to sign in.')
    setApiSession({ token: tokenBody.access_token, onUnauthorized: logout })
    try {
      const profileResponse = await apiRequest('/auth/me')
      if (!profileResponse.ok) throw new Error('Unable to sign in.')
      const profile: unknown = await profileResponse.json()
      if (!profile || typeof profile !== 'object' || !('username' in profile) ||
          typeof profile.username !== 'string' || !('role' in profile) ||
          (profile.role !== 'admin' && profile.role !== 'viewer') ||
          !('is_active' in profile) || profile.is_active !== true) throw new Error('Unable to sign in.')
      setUser({ username: profile.username, role: profile.role, is_active: true })
    } catch (error) {
      logout()
      throw error
    }
  }

  return <AuthContext.Provider value={{ user, login, logout }}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('AuthProvider is missing.')
  return context
}