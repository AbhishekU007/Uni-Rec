# UniRec - Unified AI Recommendation Engine

A full-stack AI-powered recommendation system that provides personalized recommendations across 4 domains: Movies, Products, Music, and Courses. Features hybrid recommendation algorithms, reinforcement learning, and real-time user interaction tracking.

## Features

- 🎬 **Multi-Domain Recommendations**: Movies, Products, Music, and Courses
- 🤖 **Hybrid Recommendation Algorithms**: Combines collaborative filtering and content-based filtering
- 🧠 **Reinforcement Learning**: System learns and adapts from user interactions
- 🔐 **JWT Authentication**: Secure user authentication and session management
- 📊 **Real-time Interaction Tracking**: Like, dislike, pass, purchase, enroll actions
- 🎨 **Modern UI**: Built with React, Tailwind CSS, and dark mode support
- ⚡ **Fast API**: FastAPI backend with async support

## Tech Stack

### Backend
- **Framework**: FastAPI with Uvicorn
- **Language**: Python 3.11+
- **ML Libraries**: scikit-learn, pandas, numpy, scipy, LightGBM
- **Authentication**: JWT tokens with bcrypt password hashing
- **Data Storage**: CSV files for training data, JSON for user profiles and interactions

### Frontend
- **Framework**: React 18.2 with Vite 5.x
- **Styling**: Tailwind CSS 3.3
- **Icons**: lucide-react
- **Build Tool**: Vite with hot reload

## Project Structure

```
UniRec/
├── backend/
│   ├── api.py                          # FastAPI main app
│   ├── auth.py                         # JWT auth & user management
│   ├── movie_recommender.py            # Movie domain model
│   ├── product_recommender.py          # Product domain model
│   ├── music_recommender.py            # Music domain model
│   ├── course_recommender.py           # Course domain model
│   ├── unified_engine.py               # Cross-domain aggregator
│   ├── generate_data.py                # Sample data generator
│   └── train_all_models.py             # Model training script
├── frontend/
│   ├── src/
│   │   ├── App.jsx                     # Main app with auth routing
│   │   ├── main.jsx                    # React entry point
│   │   ├── LandingPage.jsx             # Marketing landing page
│   │   ├── Auth.jsx                    # Login/signup component
│   │   ├── OnboardingQuiz.jsx          # User preference quiz
│   │   └── Dashboard.jsx               # Main recommendations dashboard
│   ├── vite.config.js                  # Vite configuration
│   └── package.json
├── data/                               # CSV training data
├── models/                             # Pickled trained models
├── requirements.txt
└── README.md
```

## Setup Instructions

### Prerequisites

- Python 3.11 or higher
- Node.js 18+ and npm
- Git

### Backend Setup

1. **Create virtual environment** (Windows):
```bash
python -m venv venv
venv\Scripts\activate
```

Or on Linux/Mac:
```bash
python -m venv venv
source venv/bin/activate
```

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Generate sample data**:
```bash
python backend/generate_data.py
```

4. **Train all models**:
```bash
python backend/train_all_models.py
```

5. **Start backend server**:
```bash
cd backend
python api.py
```

The backend will start on `http://localhost:8000`

### Frontend Setup

1. **Navigate to frontend directory**:
```bash
cd frontend
```

2. **Install dependencies**:
```bash
npm install
```

3. **Start development server**:
```bash
npm run dev
```

The frontend will start on `http://localhost:5173`

## Usage

1. **Sign Up**: Create a new account on the landing page
2. **Complete Quiz**: Answer the onboarding quiz to set preferences
3. **View Recommendations**: Browse personalized recommendations across all domains
4. **Interact**: Like, dislike, or rate items to improve recommendations
5. **Learn from Actions**: Click "Learn from Actions" to update preferences based on interactions

## API Endpoints

### Authentication
- `POST /api/auth/signup` - Create new user account
- `POST /api/auth/login` - Login and get JWT token

### Recommendations
- `GET /api/recommendations/unified/{user_id}` - Get unified recommendations
- `GET /api/recommendations/movies/{user_id}` - Movie recommendations
- `GET /api/recommendations/products/{user_id}` - Product recommendations
- `GET /api/recommendations/music/{user_id}` - Music recommendations
- `GET /api/recommendations/courses/{user_id}` - Course recommendations

### Interactions
- `POST /api/interactions/log` - Log user interaction
- `GET /api/interactions/stats/{user_id}` - Get interaction statistics
- `POST /api/preferences/update-from-interactions` - Update preferences from interactions

## Algorithm Details

### Movie Recommender
- Hybrid collaborative filtering + content-based filtering
- Uses TF-IDF on genres, cast, director, and descriptions
- Combines user-item rating matrix with content similarity

### Product Recommender
- Purchase-based collaborative filtering
- Content-based on categories, brands, and descriptions
- Weighted by recent purchases and verified purchases

### Music Recommender
- Listening history collaborative filtering
- Audio feature embeddings (tempo, energy, valence, etc.)
- Genre and artist content similarity

### Course Recommender
- Content-based with topic balancing
- Difficulty progression (recommends next level up)
- Reinforcement learning topic rebalancing

### Unified Engine
- Aggregates recommendations from all domains
- Applies reinforcement learning boosts:
  - Like: +0.8 boost
  - Dislike: -0.8 penalty
  - Pass: -0.3 penalty
  - Purchase/Enroll: +1.0 boost
  - Rating: Normalized to [-1, 1] scale

## Development

### Running Tests

The project includes comprehensive error handling and can be tested by:

1. Testing authentication flow
2. Generating recommendations for different users
3. Logging interactions and observing RL boosts
4. Testing cross-domain recommendations

### Environment Variables

Create a `.env` file in the frontend directory (optional):
```
VITE_API_URL=http://localhost:8000
```

## Troubleshooting

### CORS Issues
- Ensure backend CORS is configured for localhost (already set in code)
- Check that backend is running on port 8000

### Model Loading Errors
- Ensure you've run `generate_data.py` and `train_all_models.py`
- Check that model files exist in `models/` directory

### Port Conflicts
- Backend: Change port in `backend/api.py` (default: 8000)
- Frontend: Change port in `frontend/vite.config.js` (default: 5173)

## License

This project is open source and available for educational purposes.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Acknowledgments

Built with FastAPI, React, scikit-learn, and modern web technologies.

