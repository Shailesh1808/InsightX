import { createContext, useContext, useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [token, setToken] = useState(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    const storedToken = localStorage.getItem('insightx_token')
    const storedUser = localStorage.getItem('insightx_user')
    if (storedToken && storedUser) {
      try {
        setToken(storedToken)
        setUser(JSON.parse(storedUser))
      } catch {
        localStorage.removeItem('insightx_token')
        localStorage.removeItem('insightx_user')
      }
    }
    setIsLoading(false)
  }, [])

  const authLogin = (tokenValue, userValue) => {
    localStorage.setItem('insightx_token', tokenValue)
    localStorage.setItem('insightx_user', JSON.stringify(userValue))
    setToken(tokenValue)
    setUser(userValue)
  }

  const authLogout = () => {
    localStorage.removeItem('insightx_token')
    localStorage.removeItem('insightx_user')
    setToken(null)
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, token, isLoading, authLogin, authLogout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  return useContext(AuthContext)
}
