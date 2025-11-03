"""
Movie Recommendation Engine - Hybrid Collaborative Filtering + Content-Based
"""
import pickle
import os
import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from scipy.sparse import csr_matrix
import warnings
warnings.filterwarnings('ignore')

class MovieRecommender:
    """Hybrid movie recommendation system"""
    
    def __init__(self):
        self.ratings_df = None
        self.movies_df = None
        self.user_item_matrix = None
        self.item_item_sim = None
        self.tfidf_vectorizer = None
        self.movie_tfidf = None
        self.user_ids_map = None
        self.item_ids_map = None
        self.alpha = 0.7  # Collaborative filtering weight
        self.beta = 0.3   # Content-based weight
    
    def prepare_data(self, ratings_csv: str, movies_csv: str):
        """Load and prepare training data"""
        self.ratings_df = pd.read_csv(ratings_csv)
        self.movies_df = pd.read_csv(movies_csv)
        
        # Create mappings for user and item IDs
        unique_users = sorted(self.ratings_df['user_id'].unique())
        unique_items = sorted(self.ratings_df['movie_id'].unique())
        self.user_ids_map = {uid: idx for idx, uid in enumerate(unique_users)}
        self.item_ids_map = {mid: idx for idx, mid in enumerate(unique_items)}
        
        print(f"Loaded {len(self.ratings_df)} ratings from {len(unique_users)} users and {len(unique_items)} movies")
    
    def train(self):
        """Train collaborative and content-based models"""
        if self.ratings_df is None or self.movies_df is None:
            raise ValueError("Data not prepared. Call prepare_data() first.")
        
        # Build user-item rating matrix
        n_users = len(self.user_ids_map)
        n_items = len(self.item_ids_map)
        
        rows = [self.user_ids_map[uid] for uid in self.ratings_df['user_id']]
        cols = [self.item_ids_map[mid] for mid in self.ratings_df['movie_id']]
        values = self.ratings_df['rating'].values
        
        self.user_item_matrix = csr_matrix((values, (rows, cols)), shape=(n_users, n_items))
        
        # Compute item-item similarity (collaborative filtering)
        item_similarity_matrix = cosine_similarity(self.user_item_matrix.T)
        self.item_item_sim = csr_matrix(item_similarity_matrix)
        
        # Content-based: TF-IDF on genres, cast, director
        self.movies_df['content'] = (
            self.movies_df['genres'].fillna('') + ' ' +
            self.movies_df['cast'].fillna('') + ' ' +
            self.movies_df['director'].fillna('') + ' ' +
            self.movies_df['description'].fillna('')
        )
        
        self.tfidf_vectorizer = TfidfVectorizer(max_features=500, stop_words='english', ngram_range=(1, 2))
        self.movie_tfidf = self.tfidf_vectorizer.fit_transform(self.movies_df['content'])
        
        print(f"Trained movie recommender: {n_users} users, {n_items} movies")
    
    def recommend(self, user_id: int, n: int = 20, user_preferences: dict = None) -> list:
        """Generate recommendations for a user"""
        if self.user_item_matrix is None:
            raise ValueError("Model not trained. Call train() first.")
        
        user_preferences = user_preferences or {}
        # Extract from flat structure
        favorite_genres = user_preferences.get("favorite_genres", [])
        
        # Check if user exists in training data
        if user_id not in self.user_ids_map:
            # Cold start: return popular movies filtered by user preferences
            return self._get_popular_movies(n, favorite_genres=favorite_genres)
        
        user_idx = self.user_ids_map[user_id]
        user_ratings = self.user_item_matrix[user_idx].toarray().flatten()
        
        # Collaborative filtering predictions
        cf_scores = np.zeros(len(self.item_ids_map))
        rated_items = np.where(user_ratings > 0)[0]
        
        if len(rated_items) > 0:
            for item_idx in range(len(self.item_ids_map)):
                if user_ratings[item_idx] > 0:
                    continue  # Skip already rated
                # Weighted average of similar items user has rated
                similarities = self.item_item_sim[item_idx, rated_items].toarray().flatten()
                ratings = user_ratings[rated_items]
                if similarities.sum() > 0:
                    cf_scores[item_idx] = np.dot(similarities, ratings) / (similarities.sum() + 1e-6)
        
        # Content-based filtering
        user_rated_movies = self.ratings_df[self.ratings_df['user_id'] == user_id]['movie_id'].values
        
        # Create content scores aligned with item_ids_map
        content_scores_full = np.zeros(len(self.movies_df))
        
        if len(user_rated_movies) > 0:
            # Get average TF-IDF vector of movies user liked (rating >= 4)
            liked_movies = self.ratings_df[
                (self.ratings_df['user_id'] == user_id) & 
                (self.ratings_df['rating'] >= 4)
            ]['movie_id'].values
            
            if len(liked_movies) > 0:
                liked_indices = [self.movies_df[self.movies_df['movie_id'] == mid].index[0] 
                               for mid in liked_movies if mid in self.movies_df['movie_id'].values]
                if len(liked_indices) > 0:
                    user_profile = np.asarray(self.movie_tfidf[liked_indices].mean(axis=0))
                    content_scores_full = cosine_similarity(user_profile, self.movie_tfidf).flatten()
                else:
                    content_scores_full = np.zeros(len(self.movies_df))
            else:
                content_scores_full = np.zeros(len(self.movies_df))
        else:
            # Cold start: use genre preferences if available
            content_scores_full = np.ones(len(self.movies_df)) * 0.5
        
        # Map content scores to match cf_scores dimensions (only items in item_ids_map)
        content_scores = np.zeros(len(self.item_ids_map))
        for movie_id, item_idx in self.item_ids_map.items():
            movie_df_idx = self.movies_df[self.movies_df['movie_id'] == movie_id].index
            if len(movie_df_idx) > 0:
                content_scores[item_idx] = content_scores_full[movie_df_idx[0]]
        
        # Normalize scores
        if cf_scores.max() > 0:
            cf_scores = cf_scores / (cf_scores.max() + 1e-6)
        if content_scores.max() > 0:
            content_scores = content_scores / (content_scores.max() + 1e-6)
        
        # Hybrid combination
        final_scores = self.alpha * cf_scores + self.beta * content_scores
        
        # Filter by favorite genres first
        filtered_movies_df = self.movies_df.copy()
        if favorite_genres:
            # Only keep movies that match favorite genres
            filtered_movies_df = filtered_movies_df[
                filtered_movies_df['genres'].apply(
                    lambda movie_genres: any(
                        genre.lower() in str(movie_genres).lower() 
                        for genre in favorite_genres
                    )
                )
            ]
            print(f"[DEBUG MOVIES] Filtered to {len(filtered_movies_df)} movies matching {favorite_genres}")
        
        # Get top N recommendations from filtered movies
        scores_dict = {}
        for idx, row in filtered_movies_df.iterrows():
            movie_id = row['movie_id']
            if movie_id in self.item_ids_map:
                item_idx = self.item_ids_map[movie_id]
                if item_idx < len(final_scores):
                    score = final_scores[item_idx]
                    # Boost matching movies
                    if favorite_genres:
                        score *= 1.2
                    scores_dict[movie_id] = score
        
        # Filter out already rated movies
        user_rated_set = set(user_rated_movies)
        scores_dict = {mid: score for mid, score in scores_dict.items() 
                      if mid not in user_rated_set}
        
        top_movies = sorted(scores_dict.items(), key=lambda x: x[1], reverse=True)[:n]
        
        recommendations = []
        for movie_id, score in top_movies:
            movie = self.movies_df[self.movies_df['movie_id'] == movie_id].iloc[0]
            recommendations.append({
                'item_id': int(movie_id),
                'title': movie['title'],
                'genres': movie['genres'],
                'year': int(movie.get('year', 0)),
                'director': movie.get('director', 'Unknown'),
                'rating': float(movie.get('rating', 0)),
                'description': movie.get('description', ''),
                'score': float(score),
                'domain': 'movies'
            })
        
        return recommendations
    
    def _get_popular_movies(self, n: int, favorite_genres: list = None) -> list:
        """Get popular movies for cold start"""
        favorite_genres = favorite_genres or []
        
        if favorite_genres:
            # Filter by favorite genres first
            filtered_movies = self.movies_df[
                self.movies_df['genres'].apply(
                    lambda x: any(genre.lower() in str(x).lower() for genre in favorite_genres)
                )
            ]
            if len(filtered_movies) >= n:
                popular = filtered_movies.nlargest(n, 'rating')
            else:
                # If not enough matching movies, fill with other popular ones
                popular = filtered_movies.nlargest(len(filtered_movies), 'rating')
                remaining = n - len(popular)
                other_movies = self.movies_df[~self.movies_df['movie_id'].isin(popular['movie_id'])]
                popular = pd.concat([popular, other_movies.nlargest(remaining, 'rating')])
        else:
            popular = self.movies_df.nlargest(n, 'rating')
        
        return [{
            'item_id': int(row['movie_id']),
            'title': row['title'],
            'genres': row['genres'],
            'year': int(row.get('year', 0)),
            'director': row.get('director', 'Unknown'),
            'rating': float(row.get('rating', 0)),
            'description': row.get('description', ''),
            'score': float(row.get('rating', 0)) / 5.0,
            'domain': 'movies'
        } for _, row in popular.iterrows()]
    
    def save_model(self, path: str):
        """Save trained model to pickle file"""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            pickle.dump({
                'user_item_matrix': self.user_item_matrix,
                'item_item_sim': self.item_item_sim,
                'tfidf_vectorizer': self.tfidf_vectorizer,
                'movie_tfidf': self.movie_tfidf,
                'user_ids_map': self.user_ids_map,
                'item_ids_map': self.item_ids_map,
                'movies_df': self.movies_df,
                'ratings_df': self.ratings_df,
                'alpha': self.alpha,
                'beta': self.beta
            }, f)
        print(f"Saved movie recommender to {path}")
    
    def load_model(self, path: str):
        """Load trained model from pickle file"""
        with open(path, 'rb') as f:
            model_data = pickle.load(f)
            self.user_item_matrix = model_data['user_item_matrix']
            self.item_item_sim = model_data['item_item_sim']
            self.tfidf_vectorizer = model_data['tfidf_vectorizer']
            self.movie_tfidf = model_data['movie_tfidf']
            self.user_ids_map = model_data['user_ids_map']
            self.item_ids_map = model_data['item_ids_map']
            self.movies_df = model_data['movies_df']
            self.ratings_df = model_data['ratings_df']
            self.alpha = model_data.get('alpha', 0.7)
            self.beta = model_data.get('beta', 0.3)
        print(f"Loaded movie recommender from {path}")

