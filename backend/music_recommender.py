"""
Music Recommendation Engine - Listening History CF + Audio Features
"""
import pickle
import os
import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.decomposition import PCA
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import StandardScaler
from scipy.sparse import csr_matrix
import warnings
warnings.filterwarnings('ignore')

class MusicRecommender:
    """Hybrid music recommendation system"""
    
    def __init__(self):
        self.listening_df = None
        self.tracks_df = None
        self.user_item_matrix = None
        self.item_item_sim = None
        self.tfidf_vectorizer = None
        self.track_tfidf = None
        self.audio_scaler = None
        self.audio_pca = None
        self.audio_features = None
        self.user_ids_map = None
        self.item_ids_map = None
        self.alpha = 0.5  # Collaborative filtering weight
        self.beta = 0.3   # Content-based (text) weight
        self.gamma = 0.2  # Audio features weight
    
    def prepare_data(self, listening_csv: str, tracks_csv: str):
        """Load and prepare training data"""
        self.listening_df = pd.read_csv(listening_csv)
        self.tracks_df = pd.read_csv(tracks_csv)
        
        # Create mappings
        unique_users = sorted(self.listening_df['user_id'].unique())
        unique_items = sorted(self.listening_df['track_id'].unique())
        self.user_ids_map = {uid: idx for idx, uid in enumerate(unique_users)}
        self.item_ids_map = {tid: idx for idx, tid in enumerate(unique_items)}
        
        print(f"Loaded {len(self.listening_df)} listening records from {len(unique_users)} users and {len(unique_items)} tracks")
    
    def train(self):
        """Train collaborative and content-based models"""
        if self.listening_df is None or self.tracks_df is None:
            raise ValueError("Data not prepared. Call prepare_data() first.")
        
        # Build user-track listening matrix (implicit feedback from play counts)
        n_users = len(self.user_ids_map)
        n_items = len(self.item_ids_map)
        
        # Normalize play counts (log transform)
        self.listening_df['normalized_plays'] = np.log1p(self.listening_df['play_count'])
        
        rows = [self.user_ids_map[uid] for uid in self.listening_df['user_id']]
        cols = [self.item_ids_map[tid] for tid in self.listening_df['track_id']]
        values = self.listening_df['normalized_plays'].values
        
        self.user_item_matrix = csr_matrix((values, (rows, cols)), shape=(n_users, n_items))
        
        # Compute item-item similarity
        item_similarity_matrix = cosine_similarity(self.user_item_matrix.T)
        self.item_item_sim = csr_matrix(item_similarity_matrix)
        
        # Content-based: TF-IDF on genres and artists
        self.tracks_df['text_content'] = (
            self.tracks_df['genre'].fillna('') + ' ' +
            self.tracks_df['artist'].fillna('') + ' ' +
            self.tracks_df.get('album', pd.Series('')).fillna('')
        )
        
        self.tfidf_vectorizer = TfidfVectorizer(max_features=300, stop_words='english')
        self.track_tfidf = self.tfidf_vectorizer.fit_transform(self.tracks_df['text_content'])
        
        # Audio features: tempo, energy, valence, acousticness, danceability
        audio_cols = ['tempo', 'energy', 'valence', 'acousticness', 'danceability']
        available_cols = [col for col in audio_cols if col in self.tracks_df.columns]
        
        if len(available_cols) > 0:
            audio_data = self.tracks_df[available_cols].fillna(0).values
            self.audio_scaler = StandardScaler()
            audio_scaled = self.audio_scaler.fit_transform(audio_data)
            self.audio_pca = PCA(n_components=min(3, len(available_cols)))
            self.audio_features = self.audio_pca.fit_transform(audio_scaled)
        else:
            self.audio_features = np.zeros((len(self.tracks_df), 3))
        
        print(f"Trained music recommender: {n_users} users, {n_items} tracks")
    
    def recommend(self, user_id: int, n: int = 20, genre: str = None, user_preferences: dict = None) -> list:
        """Generate recommendations for a user"""
        if self.user_item_matrix is None:
            raise ValueError("Model not trained. Call train() first.")
        
        user_preferences = user_preferences or {}
        # Extract from flat structure
        music_preferences = user_preferences.get("music_preferences", [])
        
        if user_id not in self.user_ids_map:
            return self._get_popular_tracks(n, genre, music_preferences=music_preferences)
        
        user_idx = self.user_ids_map[user_id]
        user_listens = self.user_item_matrix[user_idx].toarray().flatten()
        
        # Collaborative filtering
        cf_scores = np.zeros(len(self.item_ids_map))
        listened_items = np.where(user_listens > 0)[0]
        
        if len(listened_items) > 0:
            for item_idx in range(len(self.item_ids_map)):
                if user_listens[item_idx] > 0:
                    continue
                similarities = self.item_item_sim[item_idx, listened_items].toarray().flatten()
                listens = user_listens[listened_items]
                if similarities.sum() > 0:
                    cf_scores[item_idx] = np.dot(similarities, listens) / (similarities.sum() + 1e-6)
        
        # Content-based: text features
        user_listened_tracks = self.listening_df[self.listening_df['user_id'] == user_id]['track_id'].values
        
        # Create text scores aligned with item_ids_map
        text_scores_full = np.zeros(len(self.tracks_df))
        audio_scores_full = np.zeros(len(self.tracks_df))
        
        if len(user_listened_tracks) > 0:
            liked_tracks = self.listening_df[
                (self.listening_df['user_id'] == user_id) & 
                (self.listening_df['play_count'] >= 5)  # Frequently listened
            ]['track_id'].values
            
            if len(liked_tracks) > 0:
                liked_indices = [self.tracks_df[self.tracks_df['track_id'] == tid].index[0] 
                               for tid in liked_tracks if tid in self.tracks_df['track_id'].values]
                if len(liked_indices) > 0:
                    user_profile = np.asarray(self.track_tfidf[liked_indices].mean(axis=0))
                    text_scores_full = cosine_similarity(user_profile, self.track_tfidf).flatten()
                else:
                    text_scores_full = np.zeros(len(self.tracks_df))
            else:
                text_scores_full = np.zeros(len(self.tracks_df))
        else:
            text_scores_full = np.ones(len(self.tracks_df)) * 0.5
        
        # Audio feature similarity
        if len(user_listened_tracks) > 0:
            liked_tracks = self.listening_df[
                (self.listening_df['user_id'] == user_id) & 
                (self.listening_df['play_count'] >= 5)
            ]['track_id'].values
            
            if len(liked_tracks) > 0:
                liked_indices = [self.tracks_df[self.tracks_df['track_id'] == tid].index[0] 
                               for tid in liked_tracks if tid in self.tracks_df['track_id'].values]
                if len(liked_indices) > 0:
                    user_audio_profile = np.asarray(self.audio_features[liked_indices].mean(axis=0))
                    audio_scores_full = cosine_similarity([user_audio_profile], self.audio_features).flatten()
                else:
                    audio_scores_full = np.zeros(len(self.tracks_df))
            else:
                audio_scores_full = np.zeros(len(self.tracks_df))
        else:
            audio_scores_full = np.ones(len(self.tracks_df)) * 0.5
        
        # Map content scores to match cf_scores dimensions (only items in item_ids_map)
        text_scores = np.zeros(len(self.item_ids_map))
        audio_scores = np.zeros(len(self.item_ids_map))
        for track_id, item_idx in self.item_ids_map.items():
            track_df_idx = self.tracks_df[self.tracks_df['track_id'] == track_id].index
            if len(track_df_idx) > 0:
                text_scores[item_idx] = text_scores_full[track_df_idx[0]]
                audio_scores[item_idx] = audio_scores_full[track_df_idx[0]]
        
        # Normalize scores
        if cf_scores.max() > 0:
            cf_scores = cf_scores / (cf_scores.max() + 1e-6)
        if text_scores.max() > 0:
            text_scores = text_scores / (text_scores.max() + 1e-6)
        if audio_scores.max() > 0:
            audio_scores = audio_scores / (audio_scores.max() + 1e-6)
        
        # Hybrid combination
        final_scores = self.alpha * cf_scores + self.beta * text_scores + self.gamma * audio_scores
        
        # Filter by music preferences first
        filtered_tracks_df = self.tracks_df.copy()
        if music_preferences:
            # Only keep tracks that match preferred genres
            filtered_tracks_df = filtered_tracks_df[
                filtered_tracks_df['genre'].apply(
                    lambda track_genre: any(
                        pref.lower() in str(track_genre).lower() or str(track_genre).lower() in pref.lower() 
                        for pref in music_preferences
                    )
                )
            ]
            print(f"[DEBUG MUSIC] Filtered to {len(filtered_tracks_df)} tracks matching {music_preferences}")
        
        # Build scores dict from filtered tracks
        scores_dict = {}
        for idx, row in filtered_tracks_df.iterrows():
            track_id = row['track_id']
            if track_id in self.item_ids_map:
                if genre is None or row['genre'] == genre:
                    item_idx = self.item_ids_map[track_id]
                    if item_idx < len(final_scores):
                        score = final_scores[item_idx]
                        # Boost matching tracks
                        if music_preferences:
                            score *= 1.2
                        scores_dict[track_id] = score
        
        # Filter out already listened
        user_listened_set = set(user_listened_tracks)
        scores_dict = {tid: score for tid, score in scores_dict.items() 
                      if tid not in user_listened_set}
        
        top_tracks = sorted(scores_dict.items(), key=lambda x: x[1], reverse=True)[:n]
        
        recommendations = []
        for track_id, score in top_tracks:
            track = self.tracks_df[self.tracks_df['track_id'] == track_id].iloc[0]
            recommendations.append({
                'item_id': int(track_id),
                'title': track['title'],
                'artist': track['artist'],
                'album': track.get('album', 'Unknown'),
                'genre': track['genre'],
                'duration': float(track.get('duration', 0)),
                'tempo': float(track.get('tempo', 0)),
                'energy': float(track.get('energy', 0)),
                'year': int(track.get('year', 0)),
                'score': float(score),
                'domain': 'music'
            })
        
        return recommendations
    
    def _get_popular_tracks(self, n: int, genre: str = None, music_preferences: list = None) -> list:
        """Get popular tracks for cold start"""
        music_preferences = music_preferences or []
        tracks = self.tracks_df.copy()
        
        if genre:
            tracks = tracks[tracks['genre'] == genre]
        elif music_preferences:
            # Filter by preferred genres
            filtered_tracks = tracks[
                tracks['genre'].apply(
                    lambda x: any(pref.lower() in str(x).lower() or str(x).lower() in pref.lower() for pref in music_preferences)
                )
            ]
            if len(filtered_tracks) >= n:
                tracks = filtered_tracks
            else:
                # Mix preferred with other popular tracks
                other_tracks = tracks[~tracks['track_id'].isin(filtered_tracks['track_id'])]
                tracks = pd.concat([filtered_tracks, other_tracks])
        
        # Sort by some popularity metric (using duration as proxy if no explicit rating)
        popular = tracks.head(min(n, len(tracks))) if 'rating' not in tracks.columns else tracks.nlargest(min(n, len(tracks)), 'rating')
        return [{
            'item_id': int(row['track_id']),
            'title': row['title'],
            'artist': row['artist'],
            'album': row.get('album', 'Unknown'),
            'genre': row['genre'],
            'duration': float(row.get('duration', 0)),
            'tempo': float(row.get('tempo', 0)),
            'energy': float(row.get('energy', 0)),
            'year': int(row.get('year', 0)),
            'score': 0.8,
            'domain': 'music'
        } for _, row in popular.iterrows()]
    
    def save_model(self, path: str):
        """Save trained model"""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            pickle.dump({
                'user_item_matrix': self.user_item_matrix,
                'item_item_sim': self.item_item_sim,
                'tfidf_vectorizer': self.tfidf_vectorizer,
                'track_tfidf': self.track_tfidf,
                'audio_scaler': self.audio_scaler,
                'audio_pca': self.audio_pca,
                'audio_features': self.audio_features,
                'user_ids_map': self.user_ids_map,
                'item_ids_map': self.item_ids_map,
                'tracks_df': self.tracks_df,
                'listening_df': self.listening_df,
                'alpha': self.alpha,
                'beta': self.beta,
                'gamma': self.gamma
            }, f)
        print(f"Saved music recommender to {path}")
    
    def load_model(self, path: str):
        """Load trained model"""
        with open(path, 'rb') as f:
            model_data = pickle.load(f)
            self.user_item_matrix = model_data['user_item_matrix']
            self.item_item_sim = model_data['item_item_sim']
            self.tfidf_vectorizer = model_data['tfidf_vectorizer']
            self.track_tfidf = model_data['track_tfidf']
            self.audio_scaler = model_data.get('audio_scaler')
            self.audio_pca = model_data.get('audio_pca')
            self.audio_features = model_data.get('audio_features')
            self.user_ids_map = model_data['user_ids_map']
            self.item_ids_map = model_data['item_ids_map']
            self.tracks_df = model_data['tracks_df']
            self.listening_df = model_data['listening_df']
            self.alpha = model_data.get('alpha', 0.5)
            self.beta = model_data.get('beta', 0.3)
            self.gamma = model_data.get('gamma', 0.2)
        print(f"Loaded music recommender from {path}")

