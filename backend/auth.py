"""
JWT Authentication and User Management for UniRec
"""
import json
import os
import bcrypt
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from jose import JWTError, jwt
from passlib.context import CryptContext

# Configuration
SECRET_KEY = "your-secret-key-change-in-production-uni-rec-2024"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_DAYS = 7

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

USERS_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "users.json")

def ensure_data_dir():
    """Ensure data directory exists"""
    os.makedirs(os.path.dirname(USERS_FILE), exist_ok=True)

def load_users() -> Dict[int, Dict[str, Any]]:
    """Load users from JSON file"""
    ensure_data_dir()
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_users(users: Dict[int, Dict[str, Any]]):
    """Save users to JSON file"""
    ensure_data_dir()
    with open(USERS_FILE, 'w') as f:
        json.dump(users, f, indent=2)

class UserManager:
    """Manages user accounts and authentication"""
    
    def __init__(self):
        self.users = load_users()
        self._max_internal_id = max([u.get('internal_user_id', 0) for u in self.users.values()] or [0])
    
    def create_user(self, email: str, password: str, username: str, quiz_responses: Optional[Dict] = None) -> Dict[str, Any]:
        """Create a new user account"""
        # Check if email already exists
        if any(u.get('email') == email for u in self.users.values()):
            raise ValueError("Email already registered")
        
        # Hash password
        hashed_password = bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt()).decode('utf-8')
        
        # Extract preferences from quiz
        preferences = {
            "favorite_genres": quiz_responses.get("movie_genres", []) if quiz_responses else [],
            "preferred_categories": quiz_responses.get("product_categories", []) if quiz_responses else [],
            "music_preferences": quiz_responses.get("music_genres", []) if quiz_responses else [],
            "learning_topics": quiz_responses.get("learning_topics", []) if quiz_responses else []
        }
        
        # Assign IDs
        user_id = max([int(k) for k in self.users.keys()] or [0]) + 1
        self._max_internal_id += 1
        internal_user_id = self._max_internal_id
        
        user = {
            "id": user_id,
            "internal_user_id": internal_user_id,
            "email": email,
            "username": username,
            "password": hashed_password,
            "preferences": preferences,
            "created_at": datetime.now().isoformat(),
            "last_login": None
        }
        
        self.users[str(user_id)] = user
        save_users(self.users)
        return user
    
    def authenticate_user(self, email: str, password: str) -> Optional[Dict[str, Any]]:
        """Authenticate user and return user object if valid"""
        for user in self.users.values():
            if user.get('email') == email:
                if bcrypt.checkpw(password.encode('utf-8'), user['password'].encode('utf-8')):
                    # Update last login
                    user['last_login'] = datetime.now().isoformat()
                    save_users(self.users)
                    return user
                return None
        return None
    
    def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get user by ID"""
        return self.users.get(str(user_id))
    
    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Get user by email"""
        for user in self.users.values():
            if user.get('email') == email:
                return user
        return None
    
    def get_user_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get user by ID"""
        return self.users.get(str(user_id))
    
    def update_user_preferences(self, user_id: int, preferences: Dict[str, Any]):
        """Update user preferences"""
        user = self.users.get(str(user_id))
        if user:
            # Replace the entire preferences dict instead of updating to avoid nested structures
            user['preferences'] = preferences
            save_users(self.users)

def create_access_token(data: dict) -> str:
    """Create JWT access token"""
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(days=ACCESS_TOKEN_EXPIRE_DAYS)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt

def verify_token(token: str) -> Optional[Dict[str, Any]]:
    """Verify and decode JWT token"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None

