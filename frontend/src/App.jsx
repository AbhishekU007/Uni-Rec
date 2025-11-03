import { useState, useEffect } from 'react'
import LandingPage from './LandingPage'
import Auth from './Auth'
import OnboardingQuiz from './OnboardingQuiz'
import Dashboard from './Dashboard'

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

function App() {
  const [authState, setAuthState] = useState('loading') // 'loading' | 'landing' | 'auth' | 'authenticated'
  const [authMode, setAuthMode] = useState('login') // 'login' | 'signup'
  const [user, setUser] = useState(null)
  const [token, setToken] = useState(null)
  const [showQuiz, setShowQuiz] = useState(false)
  const [quizAnswers, setQuizAnswers] = useState(null)

  useEffect(() => {
    checkAuth()
    
    // Listen for mode change events from Auth component
    const handleModeChange = (event) => {
      setAuthMode(event.detail)
    }
    window.addEventListener('changemode', handleModeChange)
    
    return () => {
      window.removeEventListener('changemode', handleModeChange)
    }
  }, [])

  const checkAuth = () => {
    const savedToken = localStorage.getItem('unirec_token')
    const savedUser = localStorage.getItem('unirec_user')
    
    if (savedToken && savedUser) {
      setToken(savedToken)
      setUser(JSON.parse(savedUser))
      setAuthState('authenticated')
    } else {
      setAuthState('landing')
    }
  }

  const handleNavigate = (destination) => {
    if (destination === 'signup') {
      setAuthMode('signup')
      setAuthState('auth')
    } else if (destination === 'login') {
      setAuthMode('login')
      setAuthState('auth')
    } else if (destination === 'auth') {
      // Keep current mode
      setAuthState('auth')
    } else {
      setAuthState(destination)
    }
  }

  const handleAuth = async (data) => {
    try {
      setToken(data.token)
      setUser(data.user)
      localStorage.setItem('unirec_token', data.token)
      localStorage.setItem('unirec_user', JSON.stringify(data.user))
      
      // If new signup with empty preferences, show quiz
      if (authMode === 'signup') {
        const prefs = data.user.preferences || {}
        const isEmpty = Object.values(prefs).every(arr => !arr || arr.length === 0)
        if (isEmpty) {
          setShowQuiz(true)
          setAuthState('quiz') // Explicitly set state for quiz
        } else {
          setAuthState('authenticated')
        }
      } else {
        setAuthState('authenticated')
      }
    } catch (error) {
      console.error('Error in handleAuth:', error)
      // Don't change state if there's an error
    }
  }

  const handleLogout = () => {
    setToken(null)
    setUser(null)
    localStorage.removeItem('unirec_token')
    localStorage.removeItem('unirec_user')
    setAuthState('landing')
  }

  const handleQuizSubmit = async (answers) => {
    setQuizAnswers(answers)
    
    // Update user preferences via API
    try {
      const response = await fetch(`${API_URL}/api/preferences/update`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          preferences: {
            favorite_genres: answers.movie_genres || [],
            preferred_categories: answers.product_categories || [],
            music_preferences: answers.music_genres || [],
            learning_topics: answers.learning_topics || []
          }
        })
      })
      
      if (response.ok) {
        const data = await response.json()
        // Update user in state and localStorage
        const updatedUser = { ...user, preferences: data.preferences }
        setUser(updatedUser)
        localStorage.setItem('unirec_user', JSON.stringify(updatedUser))
      }
      
      // Proceed to dashboard
      setShowQuiz(false)
      setAuthState('authenticated')
    } catch (error) {
      console.error('Error updating preferences:', error)
      // Still proceed to dashboard
      setShowQuiz(false)
      setAuthState('authenticated')
    }
  }

  if (authState === 'loading') {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50 dark:bg-gray-900">
        <div className="text-lg text-gray-600 dark:text-gray-400">Loading...</div>
      </div>
    )
  }

  if (authState === 'landing') {
    return <LandingPage onNavigate={handleNavigate} />
  }

  if (authState === 'auth') {
    return (
      <Auth
        mode={authMode}
        onAuth={handleAuth}
        onNavigate={handleNavigate}
        API_URL={API_URL}
      />
    )
  }

  if ((showQuiz || authState === 'quiz') && token) {
    return (
      <OnboardingQuiz
        onSubmit={handleQuizSubmit}
        API_URL={API_URL}
        token={token}
      />
    )
  }

  if (authState === 'authenticated') {
    return (
      <Dashboard
        user={user}
        token={token}
        onLogout={handleLogout}
        API_URL={API_URL}
      />
    )
  }

  return null
}

export default App

