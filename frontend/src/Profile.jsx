import { useState, useEffect } from 'react'
import { ArrowLeft, User, Calendar, Mail, Heart, ShoppingBag, Music, BookOpen, Edit2, Save, X } from 'lucide-react'

function Profile({ user, token, onBack, onUpdateUser, API_URL }) {
  const [isEditing, setIsEditing] = useState(false)
  const [editedPreferences, setEditedPreferences] = useState({
    favorite_genres: [],
    preferred_categories: [],
    music_preferences: [],
    learning_topics: []
  })
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState(null)

  const availableOptions = {
    favorite_genres: ['Action', 'Drama', 'Comedy', 'Sci-Fi', 'Horror', 'Romance', 'Thriller', 'Documentary'],
    preferred_categories: ['Electronics', 'Books', 'Clothing', 'Home & Kitchen', 'Sports', 'Beauty', 'Health'],
    music_preferences: ['Pop', 'Rock', 'Hip-Hop', 'Electronic', 'Jazz', 'Classical', 'Indie', 'R&B', 'Country'],
    learning_topics: ['Programming', 'Data Science', 'Business', 'Design', 'Marketing', 'Photography', 'Languages']
  }

  useEffect(() => {
    if (user?.preferences) {
      setEditedPreferences({
        favorite_genres: user.preferences.favorite_genres || [],
        preferred_categories: user.preferences.preferred_categories || [],
        music_preferences: user.preferences.music_preferences || [],
        learning_topics: user.preferences.learning_topics || []
      })
    }
  }, [user])

  const handleTogglePreference = (category, item) => {
    setEditedPreferences(prev => {
      const current = prev[category] || []
      const updated = current.includes(item)
        ? current.filter(i => i !== item)
        : [...current, item]
      return { ...prev, [category]: updated }
    })
  }

  const handleSave = async () => {
    setLoading(true)
    setMessage(null)

    try {
      const response = await fetch(`${API_URL}/api/preferences/update`, {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify({
          preferences: editedPreferences
        })
      })

      if (response.ok) {
        const data = await response.json()
        // Update user in parent component and localStorage
        const updatedUser = { ...user, preferences: data.preferences }
        onUpdateUser(updatedUser)
        localStorage.setItem('unirec_user', JSON.stringify(updatedUser))
        setMessage({ type: 'success', text: 'Preferences updated successfully!' })
        setIsEditing(false)
      } else {
        throw new Error('Failed to update preferences')
      }
    } catch (error) {
      setMessage({ type: 'error', text: 'Failed to update preferences. Please try again.' })
    } finally {
      setLoading(false)
      setTimeout(() => setMessage(null), 3000)
    }
  }

  const handleCancel = () => {
    // Reset to original preferences
    setEditedPreferences({
      favorite_genres: user.preferences?.favorite_genres || [],
      preferred_categories: user.preferences?.preferred_categories || [],
      music_preferences: user.preferences?.music_preferences || [],
      learning_topics: user.preferences?.learning_topics || []
    })
    setIsEditing(false)
  }

  const formatDate = (dateString) => {
    if (!dateString) return 'N/A'
    const date = new Date(dateString)
    return date.toLocaleDateString('en-US', { 
      year: 'numeric', 
      month: 'long', 
      day: 'numeric' 
    })
  }

  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900">
      {/* Header */}
      <header className="bg-white dark:bg-gray-800 shadow-md">
        <div className="container mx-auto px-6 py-4">
          <button
            onClick={onBack}
            className="flex items-center text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-white transition-colors"
          >
            <ArrowLeft className="w-5 h-5 mr-2" />
            Back to Dashboard
          </button>
        </div>
      </header>

      {/* Content */}
      <main className="container mx-auto px-6 py-8 max-w-4xl">
        {/* Profile Card */}
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow-lg p-8 mb-6">
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center gap-4">
              <div className="w-20 h-20 rounded-full bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center">
                <User className="w-10 h-10 text-white" />
              </div>
              <div>
                <h1 className="text-3xl font-bold text-gray-900 dark:text-white">
                  {user?.username || 'User'}
                </h1>
                <p className="text-gray-600 dark:text-gray-400 flex items-center gap-2 mt-1">
                  <Mail className="w-4 h-4" />
                  {user?.email || 'N/A'}
                </p>
              </div>
            </div>
          </div>

          {/* Account Info */}
          <div className="border-t border-gray-200 dark:border-gray-700 pt-6 space-y-4">
            <div className="flex items-center gap-3 text-gray-700 dark:text-gray-300">
              <Calendar className="w-5 h-5 text-blue-500" />
              <div>
                <p className="text-sm text-gray-500 dark:text-gray-400">Member Since</p>
                <p className="font-semibold">{formatDate(user?.created_at)}</p>
              </div>
            </div>
            {user?.last_login && (
              <div className="flex items-center gap-3 text-gray-700 dark:text-gray-300">
                <User className="w-5 h-5 text-green-500" />
                <div>
                  <p className="text-sm text-gray-500 dark:text-gray-400">Last Login</p>
                  <p className="font-semibold">{formatDate(user?.last_login)}</p>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Preferences Card */}
        <div className="bg-white dark:bg-gray-800 rounded-xl shadow-lg p-8">
          <div className="flex items-center justify-between mb-6">
            <h2 className="text-2xl font-bold text-gray-900 dark:text-white">Your Preferences</h2>
            {!isEditing ? (
              <button
                onClick={() => setIsEditing(true)}
                className="flex items-center gap-2 px-4 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 transition-colors"
              >
                <Edit2 className="w-4 h-4" />
                Edit Preferences
              </button>
            ) : (
              <div className="flex gap-2">
                <button
                  onClick={handleSave}
                  disabled={loading}
                  className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-lg hover:bg-green-700 transition-colors disabled:opacity-50"
                >
                  <Save className="w-4 h-4" />
                  {loading ? 'Saving...' : 'Save'}
                </button>
                <button
                  onClick={handleCancel}
                  disabled={loading}
                  className="flex items-center gap-2 px-4 py-2 bg-gray-600 text-white rounded-lg hover:bg-gray-700 transition-colors disabled:opacity-50"
                >
                  <X className="w-4 h-4" />
                  Cancel
                </button>
              </div>
            )}
          </div>

          {/* Message */}
          {message && (
            <div className={`mb-6 p-4 rounded-lg ${
              message.type === 'success' 
                ? 'bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400' 
                : 'bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-400'
            }`}>
              {message.text}
            </div>
          )}

          {/* Movie Genres */}
          <div className="mb-8">
            <div className="flex items-center gap-2 mb-4">
              <Heart className="w-5 h-5 text-red-500" />
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white">Favorite Movie Genres</h3>
            </div>
            <div className="flex flex-wrap gap-2">
              {isEditing ? (
                availableOptions.favorite_genres.map(genre => (
                  <button
                    key={genre}
                    onClick={() => handleTogglePreference('favorite_genres', genre)}
                    className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                      editedPreferences.favorite_genres?.includes(genre)
                        ? 'bg-red-500 text-white'
                        : 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600'
                    }`}
                  >
                    {genre}
                  </button>
                ))
              ) : (
                (user?.preferences?.favorite_genres?.length > 0 ? user.preferences.favorite_genres : ['None selected']).map((genre, idx) => (
                  <span
                    key={idx}
                    className="px-4 py-2 rounded-lg bg-red-100 dark:bg-red-900/30 text-red-700 dark:text-red-400 font-medium"
                  >
                    {genre}
                  </span>
                ))
              )}
            </div>
          </div>

          {/* Product Categories */}
          <div className="mb-8">
            <div className="flex items-center gap-2 mb-4">
              <ShoppingBag className="w-5 h-5 text-green-500" />
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white">Preferred Product Categories</h3>
            </div>
            <div className="flex flex-wrap gap-2">
              {isEditing ? (
                availableOptions.preferred_categories.map(category => (
                  <button
                    key={category}
                    onClick={() => handleTogglePreference('preferred_categories', category)}
                    className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                      editedPreferences.preferred_categories?.includes(category)
                        ? 'bg-green-500 text-white'
                        : 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600'
                    }`}
                  >
                    {category}
                  </button>
                ))
              ) : (
                (user?.preferences?.preferred_categories?.length > 0 ? user.preferences.preferred_categories : ['None selected']).map((category, idx) => (
                  <span
                    key={idx}
                    className="px-4 py-2 rounded-lg bg-green-100 dark:bg-green-900/30 text-green-700 dark:text-green-400 font-medium"
                  >
                    {category}
                  </span>
                ))
              )}
            </div>
          </div>

          {/* Music Preferences */}
          <div className="mb-8">
            <div className="flex items-center gap-2 mb-4">
              <Music className="w-5 h-5 text-purple-500" />
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white">Music Preferences</h3>
            </div>
            <div className="flex flex-wrap gap-2">
              {isEditing ? (
                availableOptions.music_preferences.map(genre => (
                  <button
                    key={genre}
                    onClick={() => handleTogglePreference('music_preferences', genre)}
                    className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                      editedPreferences.music_preferences?.includes(genre)
                        ? 'bg-purple-500 text-white'
                        : 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600'
                    }`}
                  >
                    {genre}
                  </button>
                ))
              ) : (
                (user?.preferences?.music_preferences?.length > 0 ? user.preferences.music_preferences : ['None selected']).map((genre, idx) => (
                  <span
                    key={idx}
                    className="px-4 py-2 rounded-lg bg-purple-100 dark:bg-purple-900/30 text-purple-700 dark:text-purple-400 font-medium"
                  >
                    {genre}
                  </span>
                ))
              )}
            </div>
          </div>

          {/* Learning Topics */}
          <div>
            <div className="flex items-center gap-2 mb-4">
              <BookOpen className="w-5 h-5 text-blue-500" />
              <h3 className="text-lg font-semibold text-gray-900 dark:text-white">Learning Topics</h3>
            </div>
            <div className="flex flex-wrap gap-2">
              {isEditing ? (
                availableOptions.learning_topics.map(topic => (
                  <button
                    key={topic}
                    onClick={() => handleTogglePreference('learning_topics', topic)}
                    className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                      editedPreferences.learning_topics?.includes(topic)
                        ? 'bg-blue-500 text-white'
                        : 'bg-gray-100 dark:bg-gray-700 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-600'
                    }`}
                  >
                    {topic}
                  </button>
                ))
              ) : (
                (user?.preferences?.learning_topics?.length > 0 ? user.preferences.learning_topics : ['None selected']).map((topic, idx) => (
                  <span
                    key={idx}
                    className="px-4 py-2 rounded-lg bg-blue-100 dark:bg-blue-900/30 text-blue-700 dark:text-blue-400 font-medium"
                  >
                    {topic}
                  </span>
                ))
              )}
            </div>
          </div>
        </div>
      </main>
    </div>
  )
}

export default Profile
