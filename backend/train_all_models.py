"""
Train all domain models and save to models/ directory
"""
import os
import sys

# Add parent directory to path
_parent_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _parent_dir not in sys.path:
    sys.path.insert(0, _parent_dir)

# Import with relative path handling
try:
    from backend.movie_recommender import MovieRecommender
    from backend.product_recommender import ProductRecommender
    from backend.music_recommender import MusicRecommender
    from backend.course_recommender import CourseRecommender
except ImportError:
    # Fallback for running from backend directory
    from movie_recommender import MovieRecommender
    from product_recommender import ProductRecommender
    from music_recommender import MusicRecommender
    from course_recommender import CourseRecommender

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
MODELS_DIR = os.path.join(BASE_DIR, "models")

os.makedirs(MODELS_DIR, exist_ok=True)

def train_movie_model():
    """Train movie recommender"""
    print("\n" + "="*50)
    print("Training Movie Recommender...")
    print("="*50)
    
    recommender = MovieRecommender()
    recommender.prepare_data(
        os.path.join(DATA_DIR, "ratings.csv"),
        os.path.join(DATA_DIR, "movies.csv")
    )
    recommender.train()
    recommender.save_model(os.path.join(MODELS_DIR, "movie_recommender.pkl"))
    
    # Test with a sample user
    try:
        if len(recommender.ratings_df) > 0:
            sample_user = recommender.ratings_df['user_id'].iloc[0]
            recs = recommender.recommend(sample_user, n=5)
            print(f"\nSample recommendations for user {sample_user}:")
            for rec in recs[:3]:
                print(f"  - {rec['title']} (score: {rec['score']:.3f})")
    except Exception as e:
        print(f"  (Sample test skipped: {e})")
    
    return recommender

def train_product_model():
    """Train product recommender"""
    print("\n" + "="*50)
    print("Training Product Recommender...")
    print("="*50)
    
    recommender = ProductRecommender()
    recommender.prepare_data(
        os.path.join(DATA_DIR, "reviews.csv"),
        os.path.join(DATA_DIR, "products.csv")
    )
    recommender.train()
    recommender.save_model(os.path.join(MODELS_DIR, "product_recommender.pkl"))
    
    # Test with a sample user
    try:
        if len(recommender.reviews_df) > 0:
            sample_user = recommender.reviews_df['user_id'].iloc[0]
            recs = recommender.recommend(sample_user, n=5)
            print(f"\nSample recommendations for user {sample_user}:")
            for rec in recs[:3]:
                print(f"  - {rec['name']} (score: {rec['score']:.3f})")
    except Exception as e:
        print(f"  (Sample test skipped: {e})")
    
    return recommender

def train_music_model():
    """Train music recommender"""
    print("\n" + "="*50)
    print("Training Music Recommender...")
    print("="*50)
    
    recommender = MusicRecommender()
    recommender.prepare_data(
        os.path.join(DATA_DIR, "listening_history.csv"),
        os.path.join(DATA_DIR, "tracks.csv")
    )
    recommender.train()
    recommender.save_model(os.path.join(MODELS_DIR, "music_recommender.pkl"))
    
    # Test with a sample user
    try:
        if len(recommender.listening_df) > 0:
            sample_user = recommender.listening_df['user_id'].iloc[0]
            recs = recommender.recommend(sample_user, n=5)
            print(f"\nSample recommendations for user {sample_user}:")
            for rec in recs[:3]:
                print(f"  - {rec['title']} by {rec['artist']} (score: {rec['score']:.3f})")
    except Exception as e:
        print(f"  (Sample test skipped: {e})")
    
    return recommender

def train_course_model():
    """Train course recommender"""
    print("\n" + "="*50)
    print("Training Course Recommender...")
    print("="*50)
    
    recommender = CourseRecommender()
    recommender.prepare_data(
        os.path.join(DATA_DIR, "enrollments.csv"),
        os.path.join(DATA_DIR, "courses.csv")
    )
    recommender.train()
    recommender.save_model(os.path.join(MODELS_DIR, "course_recommender.pkl"))
    
    # Test with a sample user
    try:
        if len(recommender.enrollments_df) > 0:
            sample_user = recommender.enrollments_df['user_id'].iloc[0]
            recs = recommender.recommend(sample_user, n=5, interaction_tracker=None)
            print(f"\nSample recommendations for user {sample_user}:")
            for rec in recs[:3]:
                print(f"  - {rec['title']} ({rec['level']}) (score: {rec['score']:.3f})")
    except Exception as e:
        print(f"  (Sample test skipped: {e})")
    
    return recommender

def main():
    """Train all models"""
    print("="*50)
    print("UniRec Model Training")
    print("="*50)
    
    # Check if data exists
    required_files = [
        "ratings.csv", "movies.csv", "reviews.csv", "products.csv",
        "listening_history.csv", "tracks.csv", "enrollments.csv", "courses.csv"
    ]
    
    missing_files = [f for f in required_files if not os.path.exists(os.path.join(DATA_DIR, f))]
    if missing_files:
        print(f"\n❌ Missing data files: {missing_files}")
        print("Please run 'python backend/generate_data.py' first!")
        return
    
    # Train all models
    movie_model = train_movie_model()
    product_model = train_product_model()
    music_model = train_music_model()
    course_model = train_course_model()
    
    print("\n" + "="*50)
    print("[SUCCESS] All models trained successfully!")
    print("="*50)
    print(f"\nModels saved to: {MODELS_DIR}")
    print("\nModel Summary:")
    print(f"  - Movie Recommender: {len(movie_model.user_ids_map)} users, {len(movie_model.item_ids_map)} movies")
    print(f"  - Product Recommender: {len(product_model.user_ids_map)} users, {len(product_model.item_ids_map)} products")
    print(f"  - Music Recommender: {len(music_model.user_ids_map)} users, {len(music_model.item_ids_map)} tracks")
    print(f"  - Course Recommender: {len(course_model.courses_df)} courses")

if __name__ == "__main__":
    main()

