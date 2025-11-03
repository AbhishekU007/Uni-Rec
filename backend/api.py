"""
FastAPI Main Application for UniRec
"""
import os
import sys
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from typing import Optional, Dict, Any
import uvicorn

# Add parent directory to path for imports
_parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

# Import with relative path handling
try:
    from backend.auth import UserManager, create_access_token, verify_token, SECRET_KEY
    from backend.movie_recommender import MovieRecommender
    from backend.product_recommender import ProductRecommender
    from backend.music_recommender import MusicRecommender
    from backend.course_recommender import CourseRecommender
    from backend.unified_engine import UnifiedRecommender, InteractionTracker
except ImportError:
    # Fallback for running from backend directory
    from auth import UserManager, create_access_token, verify_token, SECRET_KEY
    from movie_recommender import MovieRecommender
    from product_recommender import ProductRecommender
    from music_recommender import MusicRecommender
    from course_recommender import CourseRecommender
    from unified_engine import UnifiedRecommender, InteractionTracker

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
MODELS_DIR = os.path.join(BASE_DIR, "models")
INTERACTIONS_FILE = os.path.join(DATA_DIR, "interactions.json")

app = FastAPI(title="UniRec API", version="1.0.0")

# CORS Configuration
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1):\d+",
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

security = HTTPBearer()

# Global model instances
movie_recommender = None
product_recommender = None
music_recommender = None
course_recommender = None
unified_recommender = None
interaction_tracker = None
user_manager = UserManager()

# Request/Response Models
class SignupRequest(BaseModel):
    email: EmailStr
    password: str
    username: str
    quiz_responses: Optional[Dict[str, Any]] = None

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class InteractionRequest(BaseModel):
    user_id: int
    item_id: int
    domain: str
    interaction_type: str
    value: float = 1.0
    metadata: Optional[Dict[str, Any]] = None

class UpdatePreferencesRequest(BaseModel):
    preferences: Dict[str, Any]

def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)) -> Dict[str, Any]:
    """Verify JWT token and return user"""
    token = credentials.credentials
    payload = verify_token(token)
    if payload is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    
    user_id = payload.get("user_id")
    user = user_manager.get_user(user_id)
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    
    return user

def load_models():
    """Load all trained models on startup"""
    global movie_recommender, product_recommender, music_recommender
    global course_recommender, unified_recommender, interaction_tracker
    
    # Initialize as None first
    movie_recommender = None
    product_recommender = None
    music_recommender = None
    course_recommender = None
    unified_recommender = None
    interaction_tracker = None
    
    print("Loading models...")
    
    try:
        movie_recommender = MovieRecommender()
        movie_recommender.load_model(os.path.join(MODELS_DIR, "movie_recommender.pkl"))
        print("[OK] Movie recommender loaded")
    except Exception as e:
        print(f"[ERROR] Failed to load movie recommender: {e}")
    
    try:
        product_recommender = ProductRecommender()
        product_recommender.load_model(os.path.join(MODELS_DIR, "product_recommender.pkl"))
        print("[OK] Product recommender loaded")
    except Exception as e:
        print(f"[ERROR] Failed to load product recommender: {e}")
    
    try:
        music_recommender = MusicRecommender()
        music_recommender.load_model(os.path.join(MODELS_DIR, "music_recommender.pkl"))
        print("[OK] Music recommender loaded")
    except Exception as e:
        print(f"[ERROR] Failed to load music recommender: {e}")
    
    try:
        course_recommender = CourseRecommender()
        course_recommender.load_model(os.path.join(MODELS_DIR, "course_recommender.pkl"))
        print("[OK] Course recommender loaded")
    except Exception as e:
        print(f"[ERROR] Failed to load course recommender: {e}")
    
    # Initialize interaction tracker
    interaction_tracker = InteractionTracker(INTERACTIONS_FILE)
    print("[OK] Interaction tracker initialized")
    
    # Initialize unified recommender (only if all models loaded)
    if all([movie_recommender, product_recommender, music_recommender, course_recommender]):
        unified_recommender = UnifiedRecommender(
            movie_recommender, product_recommender, music_recommender,
            course_recommender, interaction_tracker
        )
        print("[OK] Unified recommender initialized")
    else:
        print("[WARNING] Unified recommender not initialized - some models are missing")

@app.on_event("startup")
async def startup_event():
    """Load models on startup"""
    try:
        load_models()
    except Exception as e:
        print(f"Warning: Error during startup: {e}")
        print("API will start but recommendations may not be available until models are loaded.")

# Health Check
@app.get("/")
async def root():
    """Health check endpoint"""
    models_status = {
        "movie": movie_recommender is not None,
        "product": product_recommender is not None,
        "music": music_recommender is not None,
        "course": course_recommender is not None,
        "unified": unified_recommender is not None
    }
    return {
        "status": "healthy",
        "models_loaded": models_status
    }

# Authentication Endpoints
@app.post("/api/auth/signup")
async def signup(request: SignupRequest):
    """Create new user account"""
    try:
        user = user_manager.create_user(
            email=request.email,
            password=request.password,
            username=request.username,
            quiz_responses=request.quiz_responses
        )
        
        token = create_access_token(data={"user_id": user["id"], "email": user["email"]})
        
        return {
            "token": token,
            "user": {
                "id": user["id"],
                "internal_user_id": user.get("internal_user_id", user["id"]),
                "email": user["email"],
                "username": user["username"],
                "preferences": user["preferences"],
                "created_at": user.get("created_at"),
                "last_login": user.get("last_login")
            }
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Registration failed: {str(e)}")

@app.post("/api/auth/login")
async def login(request: LoginRequest):
    """Login and return JWT token"""
    user = user_manager.authenticate_user(request.email, request.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    
    token = create_access_token(data={"user_id": user["id"], "email": user["email"]})
    
    return {
        "token": token,
        "user": {
            "id": user["id"],
            "internal_user_id": user.get("internal_user_id", user["id"]),
            "email": user["email"],
            "username": user["username"],
            "preferences": user["preferences"],
            "created_at": user.get("created_at"),
            "last_login": user.get("last_login")
        }
    }

# Recommendation Endpoints
@app.get("/api/recommendations/unified/{user_id}")
async def get_unified_recommendations(user_id: int, n_per_domain: int = 10):
    """Get unified recommendations across all domains"""
    if unified_recommender is None:
        raise HTTPException(status_code=503, detail="Unified recommender not available")
    
    try:
        # Get user preferences
        user = user_manager.get_user_by_id(user_id)
        user_preferences = user.get("preferences", {}) if user else {}
        
        recommendations = unified_recommender.recommend(user_id, n_per_domain=n_per_domain, user_preferences=user_preferences)
        # Always return success, even if empty (for new users)
        return {"recommendations": recommendations, "count": len(recommendations)}
    except Exception as e:
        import traceback
        error_trace = traceback.format_exc()
        print(f"Error in unified recommendations for user {user_id}: {error_trace}")
        # Return empty list instead of error for better UX
        print(f"Returning empty recommendations due to error")
        return {"recommendations": [], "count": 0, "warning": "Recommendations unavailable for new user"}

@app.get("/api/recommendations/movies/{user_id}")
async def get_movie_recommendations(user_id: int, n_recommendations: int = 20):
    """Get movie recommendations"""
    if movie_recommender is None:
        raise HTTPException(status_code=503, detail="Movie recommender not available")
    
    try:
        # Get user preferences
        user = user_manager.get_user_by_id(user_id)
        user_preferences = user.get("preferences", {}) if user else {}
        
        recommendations = unified_recommender.get_domain_recommendations(user_id, "movies", n=n_recommendations, user_preferences=user_preferences)
        return {"recommendations": recommendations, "count": len(recommendations)}
    except Exception as e:
        import traceback
        print(f"Error getting movie recommendations: {traceback.format_exc()}")
        # Return empty instead of error for new users
        return {"recommendations": [], "count": 0, "warning": "Recommendations unavailable"}

@app.get("/api/recommendations/products/{user_id}")
async def get_product_recommendations(user_id: int, n_recommendations: int = 20):
    """Get product recommendations"""
    if product_recommender is None:
        raise HTTPException(status_code=503, detail="Product recommender not available")
    
    try:
        # Get user preferences
        user = user_manager.get_user_by_id(user_id)
        user_preferences = user.get("preferences", {}) if user else {}
        
        recommendations = unified_recommender.get_domain_recommendations(user_id, "products", n=n_recommendations, user_preferences=user_preferences)
        return {"recommendations": recommendations, "count": len(recommendations)}
    except Exception as e:
        import traceback
        print(f"Error getting product recommendations: {traceback.format_exc()}")
        return {"recommendations": [], "count": 0, "warning": "Recommendations unavailable"}

@app.get("/api/recommendations/music/{user_id}")
async def get_music_recommendations(user_id: int, n_recommendations: int = 20):
    """Get music recommendations"""
    if music_recommender is None:
        raise HTTPException(status_code=503, detail="Music recommender not available")
    
    try:
        # Get user preferences
        user = user_manager.get_user_by_id(user_id)
        user_preferences = user.get("preferences", {}) if user else {}
        
        recommendations = unified_recommender.get_domain_recommendations(user_id, "music", n=n_recommendations, user_preferences=user_preferences)
        return {"recommendations": recommendations, "count": len(recommendations)}
    except Exception as e:
        import traceback
        print(f"Error getting music recommendations: {traceback.format_exc()}")
        return {"recommendations": [], "count": 0, "warning": "Recommendations unavailable"}

@app.get("/api/recommendations/courses/{user_id}")
async def get_course_recommendations(user_id: int, n_recommendations: int = 20):
    """Get course recommendations"""
    if course_recommender is None:
        raise HTTPException(status_code=503, detail="Course recommender not available")
    
    try:
        # Get user preferences
        user = user_manager.get_user_by_id(user_id)
        user_preferences = user.get("preferences", {}) if user else {}
        print(f"[DEBUG API] Course recommendations for user {user_id}, preferences: {user_preferences}")
        
        recommendations = unified_recommender.get_domain_recommendations(user_id, "courses", n=n_recommendations, user_preferences=user_preferences)
        return {"recommendations": recommendations, "count": len(recommendations)}
    except Exception as e:
        import traceback
        print(f"Error getting course recommendations: {traceback.format_exc()}")
        return {"recommendations": [], "count": 0, "warning": "Recommendations unavailable"}

# Interaction Endpoints
@app.post("/api/interactions/log")
async def log_interaction(request: InteractionRequest, current_user: Dict = Depends(get_current_user)):
    """Log a user interaction"""
    if interaction_tracker is None:
        raise HTTPException(status_code=503, detail="Interaction tracker not available")
    
    # Verify user_id matches authenticated user
    if request.user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Cannot log interactions for other users")
    
    try:
        interaction_tracker.log_interaction(
            user_id=request.user_id,
            item_id=request.item_id,
            domain=request.domain,
            interaction_type=request.interaction_type,
            value=request.value,
            metadata=request.metadata
        )
        return {"status": "logged", "message": "Interaction logged successfully"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error logging interaction: {str(e)}")

@app.get("/api/interactions/stats/{user_id}")
async def get_interaction_stats(user_id: int, current_user: Dict = Depends(get_current_user)):
    """Get interaction statistics for a user"""
    if interaction_tracker is None:
        raise HTTPException(status_code=503, detail="Interaction tracker not available")
    
    if user_id != current_user["id"]:
        raise HTTPException(status_code=403, detail="Cannot access other users' stats")
    
    try:
        stats = interaction_tracker.compute_stats(user_id)
        return stats
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error computing stats: {str(e)}")

@app.post("/api/preferences/update")
async def update_preferences(request: UpdatePreferencesRequest, current_user: Dict = Depends(get_current_user)):
    """Update user preferences"""
    try:
        user_id = current_user["id"]
        user_manager.update_user_preferences(user_id, request.preferences)
        
        # Get updated user
        updated_user = user_manager.get_user(user_id)
        
        return {
            "status": "updated",
            "message": "Preferences updated successfully",
            "preferences": updated_user.get("preferences", {})
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating preferences: {str(e)}")

@app.post("/api/preferences/update-from-interactions")
async def update_preferences_from_interactions(current_user: Dict = Depends(get_current_user)):
    """Update user preferences based on interaction history"""
    if interaction_tracker is None:
        raise HTTPException(status_code=503, detail="Interaction tracker not available")
    
    try:
        user_id = current_user["id"]
        interactions = interaction_tracker.get_user_interactions(user_id, recent_only=True)
        
        # Extract preferences from interactions
        # This is a simplified version - you can make it more sophisticated
        domain_preferences = {
            "movies": {"favorite_genres": []},
            "products": {"preferred_categories": []},
            "music": {"music_preferences": []},
            "courses": {"learning_topics": []}
        }
        
        # Update preferences based on liked items
        # (In a real system, you'd extract this from the actual item metadata)
        
        user_manager.update_user_preferences(user_id, domain_preferences)
        
        return {
            "status": "updated",
            "message": "Preferences updated from interactions",
            "preferences": current_user.get("preferences", {})
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating preferences: {str(e)}")

@app.post("/api/preferences/update")
async def update_preferences(
    request: Dict[str, Any],
    credentials: HTTPAuthorizationCredentials = Depends(security)
):
    """Update user preferences directly"""
    try:
        # Verify token
        token_data = verify_token(credentials.credentials)
        user_id = token_data.get("user_id")
        
        # Get new preferences from request
        new_preferences = request.get("preferences", {})
        
        # Update user preferences
        user_manager.update_user_preferences(user_id, new_preferences)
        
        # Get updated user
        user = user_manager.get_user_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {
            "status": "success",
            "message": "Preferences updated successfully",
            "preferences": user.get("preferences", {})
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error updating preferences: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

