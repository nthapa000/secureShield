import { createContext, useContext, useState, type ReactNode } from 'react'
import { tokenStore } from './api'

export interface User {
  id: string
  role: string
  fullName: string
  email: string
}

interface AuthState {
  user: User | null
  signIn: (user: User, token: string) => void
  signOut: () => void
}

const USER_KEY = 'secureshield.user'
const AuthContext = createContext<AuthState | null>(null)

// Keep the signed-in user (and token) for the whole app, remembered across reloads.
export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(() => {
    const saved = localStorage.getItem(USER_KEY)
    return saved ? (JSON.parse(saved) as User) : null
  })

  const signIn = (next: User, token: string) => {
    tokenStore.set(token)
    localStorage.setItem(USER_KEY, JSON.stringify(next))
    setUser(next)
  }
  const signOut = () => {
    tokenStore.clear()
    localStorage.removeItem(USER_KEY)
    setUser(null)
  }

  return <AuthContext.Provider value={{ user, signIn, signOut }}>{children}</AuthContext.Provider>
}

// Read the sign-in state; must be used inside AuthProvider.
export function useAuth(): AuthState {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used inside AuthProvider')
  return context
}
