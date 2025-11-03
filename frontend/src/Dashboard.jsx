import { useState, useEffect } from 'react'
import { 
  LogOut, ThumbsUp, ThumbsDown, X, Star, ShoppingBag, GraduationCap,
  Film, Music, Sparkles, Info, CheckCircle, XCircle, Sun, Moon, UserCircle
} from 'lucide-react'
import Profile from './Profile'

function Dashboard({ user, token, onLogout, API_URL }) {
  const [showProfile, setShowProfile] = useState(false)
  const [currentUser, setCurrentUser] = useState(user)
  const [activeTab, setActiveTab] = useState('unified')
  const [recommendations, setRecommendations] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [selectedItem, setSelectedItem] = useState(null)
  const [showModal, setShowModal] = useState(false)
  const [interactions, setInteractions] = useState({}) // Track user interactions
  const [toast, setToast] = useState(null)
  const [darkMode, setDarkMode] = useState(localStorage.getItem('darkMode') === 'true')

  const showToast = (message, type = 'success') => {
    setToast({ message, type })
    setTimeout(() => setToast(null), 3000)
  }

  useEffect(() => {
    if (darkMode) {
      document.documentElement.classList.add('dark')
    } else {
      document.documentElement.classList.remove('dark')
    }
    localStorage.setItem('darkMode', darkMode.toString())
  }, [darkMode])

  const toggleDarkMode = () => {
    setDarkMode(!darkMode)
  }

  useEffect(() => {
    fetchRecommendations()
  }, [activeTab])

  const fetchRecommendations = async () => {
    setLoading(true)
    setError(null)
    
    try {
      const user_id = user.internal_user_id || user.id
      let endpoint = ''
      
      if (activeTab === 'unified') {
        endpoint = `/api/recommendations/unified/${user_id}?n_per_domain=10`
      } else {
        endpoint = `/api/recommendations/${activeTab}/${user_id}?n_recommendations=20`
      }
      
      const response = await fetch(`${API_URL}${endpoint}`, {
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })
      
      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}))
        throw new Error(errorData.detail || `Server error: ${response.status} ${response.statusText}`)
      }
      
      const data = await response.json()
      const recs = data.recommendations || []
      setRecommendations(recs)
      
      // If no recommendations, show a helpful message instead of error
      if (recs.length === 0) {
        setError(null) // Clear any previous errors
        console.log('No recommendations available for this user (new user - recommendations will appear as you interact)')
      }
    } catch (err) {
      console.error('Error fetching recommendations:', err)
      // Only show error if it's a network/server error, not empty results
      if (err.message && !err.message.includes('Network')) {
        // Try to get more details from the error
        setError(err.message)
        showToast(`Failed to load recommendations: ${err.message}`, 'error')
      } else {
        setError('Unable to connect to server. Please check your connection and try again.')
        showToast('Network error. Please check your connection.', 'error')
      }
    } finally {
      setLoading(false)
    }
  }

  const logInteraction = async (item, interactionType, value = 1.0) => {
    const key = `${item.domain}-${item.item_id}`
    const currentInteraction = interactions[key]
    
    // Update local state immediately
    setInteractions(prev => ({
      ...prev,
      [key]: interactionType
    }))
    
    try {
      const response = await fetch(`${API_URL}/api/interactions/log`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          user_id: user.id,
          item_id: item.item_id,
          domain: item.domain,
          interaction_type: interactionType,
          value: value
        })
      })
      
      if (response.ok) {
        const messages = {
          like: 'Added to favorites',
          dislike: 'Removed from recommendations',
          pass: 'Passed on this item',
          purchase: 'Purchase logged',
          enroll: 'Enrollment logged'
        }
        showToast(messages[interactionType] || 'Interaction logged', 'success')
        
        // Refresh recommendations after interaction
        setTimeout(() => fetchRecommendations(), 1000)
      }
    } catch (err) {
      showToast('Failed to log interaction', 'error')
      // Revert interaction
      setInteractions(prev => ({
        ...prev,
        [key]: currentInteraction
      }))
    }
  }

  const handleLearnFromActions = async () => {
    try {
      const response = await fetch(`${API_URL}/api/preferences/update-from-interactions`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`
        }
      })
      
      if (response.ok) {
        showToast('Preferences updated from your interactions!', 'success')
        fetchRecommendations()
      }
    } catch (err) {
      showToast('Failed to update preferences', 'error')
    }
  }

  const renderItemCard = (item) => {
    const interactionKey = `${item.domain}-${item.item_id}`
    const currentInteraction = interactions[interactionKey]
    
    const cardBase = (
      <div className="bg-white dark:bg-gray-800 rounded-lg shadow-lg overflow-hidden hover:shadow-xl transition-shadow">
        {/* Image Placeholder */}
        <div className="w-full h-48 bg-gradient-to-br from-blue-400 to-purple-500 flex items-center justify-center">
          {item.domain === 'movies' && <Film className="w-16 h-16 text-white opacity-50" />}
          {item.domain === 'products' && <ShoppingBag className="w-16 h-16 text-white opacity-50" />}
          {item.domain === 'music' && <Music className="w-16 h-16 text-white opacity-50" />}
          {item.domain === 'courses' && <GraduationCap className="w-16 h-16 text-white opacity-50" />}
        </div>
        
        <div className="p-4">
          {/* Domain Badge */}
          <div className="flex items-center justify-between mb-2">
            <span className="px-2 py-1 text-xs font-semibold rounded bg-blue-100 dark:bg-blue-900 text-blue-800 dark:text-blue-200 capitalize">
              {item.domain}
            </span>
            {item.rl_boost !== undefined && item.rl_boost > 0 && (
              <span className="px-2 py-1 text-xs font-semibold rounded bg-green-100 dark:bg-green-900 text-green-800 dark:text-green-200 flex items-center gap-1">
                <Sparkles className="w-3 h-3" />
                RL Boost
              </span>
            )}
          </div>
          
          {/* Title */}
          <h3 className="font-bold text-gray-900 dark:text-white mb-2 line-clamp-2">
            {item.title || item.name}
          </h3>
          
          {/* Domain-specific info */}
          {item.domain === 'movies' && (
            <div className="text-sm text-gray-600 dark:text-gray-400 mb-2">
              <p>{item.genres}</p>
              <p>{item.year} • {item.director}</p>
            </div>
          )}
          
          {item.domain === 'products' && (
            <div className="text-sm text-gray-600 dark:text-gray-400 mb-2">
              <p className="font-semibold text-green-600 dark:text-green-400">${item.price?.toFixed(2)}</p>
              <p>{item.category} • {item.brand}</p>
            </div>
          )}
          
          {item.domain === 'music' && (
            <div className="text-sm text-gray-600 dark:text-gray-400 mb-2">
              <p>{item.artist}</p>
              <p>{item.genre}</p>
            </div>
          )}
          
          {item.domain === 'courses' && (
            <div className="text-sm text-gray-600 dark:text-gray-400 mb-2">
              <p>{item.instructor}</p>
              <p>{item.topic} • {item.level}</p>
            </div>
          )}
          
          {/* Rating */}
          {item.rating && (
            <div className="flex items-center gap-1 mb-3">
              <Star className="w-4 h-4 fill-yellow-400 text-yellow-400" />
              <span className="text-sm text-gray-700 dark:text-gray-300">{item.rating.toFixed(1)}</span>
            </div>
          )}
          
          {/* Interaction Buttons */}
          <div className="flex gap-2 mt-4">
            <button
              onClick={() => logInteraction(item, currentInteraction === 'like' ? null : 'like')}
              className={`flex-1 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                currentInteraction === 'like'
                  ? 'bg-green-500 text-white'
                  : 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-green-100 dark:hover:bg-green-900'
              }`}
            >
              <ThumbsUp className="w-4 h-4 inline mr-1" />
              Like
            </button>
            <button
              onClick={() => logInteraction(item, currentInteraction === 'dislike' ? null : 'dislike')}
              className={`flex-1 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                currentInteraction === 'dislike'
                  ? 'bg-red-500 text-white'
                  : 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-red-100 dark:hover:bg-red-900'
              }`}
            >
              <ThumbsDown className="w-4 h-4 inline mr-1" />
              Dislike
            </button>
            <button
              onClick={() => { setSelectedItem(item); setShowModal(true); }}
              className="px-3 py-2 rounded-lg text-sm font-medium bg-blue-100 dark:bg-blue-900 text-blue-700 dark:text-blue-300 hover:bg-blue-200 dark:hover:bg-blue-800 transition-colors"
            >
              <Info className="w-4 h-4" />
            </button>
          </div>
          
          {/* Action Buttons */}
          {item.domain === 'products' && (
            <button
              onClick={() => logInteraction(item, 'purchase', 1.0)}
              className="w-full mt-2 px-4 py-2 bg-green-600 text-white rounded-lg font-medium hover:bg-green-700 transition-colors"
            >
              <ShoppingBag className="w-4 h-4 inline mr-2" />
              Purchase
            </button>
          )}
          
          {item.domain === 'courses' && (
            <button
              onClick={() => logInteraction(item, 'enroll', 1.0)}
              className="w-full mt-2 px-4 py-2 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 transition-colors"
            >
              <GraduationCap className="w-4 h-4 inline mr-2" />
              Enroll
            </button>
          )}
        </div>
      </div>
    )
    
    return cardBase
  }

  const renderModal = () => {
    if (!selectedItem || !showModal) return null
    
    return (
      <div 
        className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4"
        onClick={() => setShowModal(false)}
      >
        <div 
          className="bg-white dark:bg-gray-800 rounded-xl shadow-2xl max-w-2xl w-full max-h-[90vh] overflow-y-auto"
          onClick={(e) => e.stopPropagation()}
        >
          <div className="p-6">
            <div className="flex justify-between items-start mb-4">
              <h2 className="text-2xl font-bold text-gray-900 dark:text-white">
                {selectedItem.title || selectedItem.name}
              </h2>
              <button
                onClick={() => setShowModal(false)}
                className="text-gray-500 hover:text-gray-700 dark:text-gray-400 dark:hover:text-gray-200"
              >
                <XCircle className="w-6 h-6" />
              </button>
            </div>
            
            <div className="space-y-4">
              {selectedItem.domain === 'movies' && (
                <>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Genres:</strong> {selectedItem.genres}</p>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Director:</strong> {selectedItem.director}</p>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Year:</strong> {selectedItem.year}</p>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Rating:</strong> {selectedItem.rating?.toFixed(1)}/5.0</p>
                  <p className="text-gray-700 dark:text-gray-300">{selectedItem.description}</p>
                </>
              )}
              
              {selectedItem.domain === 'products' && (
                <>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Category:</strong> {selectedItem.category}</p>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Brand:</strong> {selectedItem.brand}</p>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Price:</strong> ${selectedItem.price?.toFixed(2)}</p>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Rating:</strong> {selectedItem.rating?.toFixed(1)}/5.0</p>
                  <p className="text-gray-700 dark:text-gray-300">{selectedItem.description}</p>
                </>
              )}
              
              {selectedItem.domain === 'music' && (
                <>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Artist:</strong> {selectedItem.artist}</p>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Album:</strong> {selectedItem.album}</p>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Genre:</strong> {selectedItem.genre}</p>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Duration:</strong> {Math.floor(selectedItem.duration / 60)}:{(selectedItem.duration % 60).toString().padStart(2, '0')}</p>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Year:</strong> {selectedItem.year}</p>
                  {selectedItem.tempo && <p className="text-gray-600 dark:text-gray-400"><strong>Tempo:</strong> {selectedItem.tempo} BPM</p>}
                  {selectedItem.energy && <p className="text-gray-600 dark:text-gray-400"><strong>Energy:</strong> {selectedItem.energy.toFixed(2)}</p>}
                </>
              )}
              
              {selectedItem.domain === 'courses' && (
                <>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Instructor:</strong> {selectedItem.instructor}</p>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Topic:</strong> {selectedItem.topic}</p>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Level:</strong> {selectedItem.level}</p>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Duration:</strong> {selectedItem.duration} hours</p>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Rating:</strong> {selectedItem.rating?.toFixed(1)}/5.0</p>
                  <p className="text-gray-600 dark:text-gray-400"><strong>Prerequisites:</strong> {selectedItem.prerequisites}</p>
                  <p className="text-gray-700 dark:text-gray-300">{selectedItem.description}</p>
                </>
              )}
            </div>
          </div>
        </div>
      </div>
    )
  }

  // Show Profile page if requested
  if (showProfile) {
    return (
      <Profile 
        user={currentUser} 
        token={token} 
        onBack={() => setShowProfile(false)}
        onUpdateUser={setCurrentUser}
        API_URL={API_URL}
      />
    )
  }

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      {/* Header */}
      <header className="bg-white dark:bg-gray-800 shadow-md">
        <div className="container mx-auto px-6 py-4 flex justify-between items-center">
          <div className="flex items-center gap-4">
            <h1 className="text-2xl font-bold text-gray-900 dark:text-white">UniRec</h1>
            <span className="text-gray-600 dark:text-gray-400">Welcome, {user.username}</span>
          </div>
          <div className="flex gap-4 items-center">
            <button
              onClick={toggleDarkMode}
              className="p-2 rounded-lg bg-gray-100 dark:bg-gray-700 hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors"
              aria-label="Toggle dark mode"
            >
              {darkMode ? <Sun className="w-5 h-5 text-yellow-500" /> : <Moon className="w-5 h-5 text-gray-700" />}
            </button>
            <button
              onClick={() => setShowProfile(true)}
              className="px-4 py-2 bg-gray-600 text-white rounded-lg font-medium hover:bg-gray-700 transition-colors flex items-center gap-2"
            >
              <UserCircle className="w-4 h-4" />
              Profile
            </button>
            <button
              onClick={handleLearnFromActions}
              className="px-4 py-2 bg-blue-600 text-white rounded-lg font-medium hover:bg-blue-700 transition-colors flex items-center gap-2"
            >
              <Sparkles className="w-4 h-4" />
              Learn from Actions
            </button>
            <button
              onClick={onLogout}
              className="px-4 py-2 bg-red-600 text-white rounded-lg font-medium hover:bg-red-700 transition-colors flex items-center gap-2"
            >
              <LogOut className="w-4 h-4" />
              Logout
            </button>
          </div>
        </div>
      </header>

      {/* Tabs */}
      <div className="bg-white dark:bg-gray-800 border-b border-gray-200 dark:border-gray-700">
        <div className="container mx-auto px-6">
          <div className="flex gap-1">
            {['unified', 'movies', 'products', 'music', 'courses'].map((tab) => (
              <button
                key={tab}
                onClick={() => setActiveTab(tab)}
                className={`px-6 py-3 font-medium transition-colors capitalize ${
                  activeTab === tab
                    ? 'text-blue-600 dark:text-blue-400 border-b-2 border-blue-600 dark:border-blue-400'
                    : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white'
                }`}
              >
                {tab === 'unified' ? 'All' : tab}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Content */}
      <main className="container mx-auto px-6 py-8">
        {loading && (
          <div className="text-center py-12">
            <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
            <p className="mt-4 text-gray-600 dark:text-gray-400">Loading recommendations...</p>
          </div>
        )}

        {error && (
          <div className="bg-red-100 dark:bg-red-900/30 border border-red-400 text-red-700 dark:text-red-400 px-4 py-3 rounded-lg mb-4">
            <p>{error}</p>
            <button
              onClick={fetchRecommendations}
              className="mt-2 px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700"
            >
              Retry
            </button>
          </div>
        )}

        {!loading && !error && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-6">
            {recommendations.map((item, idx) => (
              <div key={`${item.domain}-${item.item_id}-${idx}`}>
                {renderItemCard(item)}
              </div>
            ))}
          </div>
        )}

        {!loading && !error && recommendations.length === 0 && (
          <div className="text-center py-12">
            <div className="max-w-md mx-auto">
              <p className="text-xl font-semibold text-gray-900 dark:text-white mb-2">
                Welcome to UniRec!
              </p>
              <p className="text-gray-600 dark:text-gray-400 mb-4">
                As a new user, we're still learning your preferences. Recommendations will appear as you interact with items.
              </p>
              <p className="text-sm text-gray-500 dark:text-gray-500">
                Try browsing different tabs or wait a moment while we prepare personalized recommendations based on your quiz answers.
              </p>
            </div>
          </div>
        )}
      </main>

      {/* Modal */}
      {renderModal()}

      {/* Toast */}
      {toast && (
        <div className={`fixed bottom-4 right-4 px-6 py-4 rounded-lg shadow-lg z-50 flex items-center gap-2 ${
          toast.type === 'success' 
            ? 'bg-green-500 text-white' 
            : 'bg-red-500 text-white'
        }`}>
          {toast.type === 'success' ? (
            <CheckCircle className="w-5 h-5" />
          ) : (
            <XCircle className="w-5 h-5" />
          )}
          <span>{toast.message}</span>
        </div>
      )}
    </div>
  )
}

export default Dashboard

