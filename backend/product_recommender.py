"""
Product Recommendation Engine - Purchase-based CF + Content-Based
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

class ProductRecommender:
    """Hybrid product recommendation system"""
    
    def __init__(self):
        self.reviews_df = None
        self.products_df = None
        self.user_item_matrix = None
        self.item_item_sim = None
        self.tfidf_vectorizer = None
        self.product_tfidf = None
        self.user_ids_map = None
        self.item_ids_map = None
        self.alpha = 0.6  # Collaborative filtering weight
        self.beta = 0.4   # Content-based weight
    
    def prepare_data(self, reviews_csv: str, products_csv: str):
        """Load and prepare training data"""
        self.reviews_df = pd.read_csv(reviews_csv)
        self.products_df = pd.read_csv(products_csv)
        
        # Create mappings
        unique_users = sorted(self.reviews_df['user_id'].unique())
        unique_items = sorted(self.reviews_df['product_id'].unique())
        self.user_ids_map = {uid: idx for idx, uid in enumerate(unique_users)}
        self.item_ids_map = {pid: idx for idx, pid in enumerate(unique_items)}
        
        print(f"Loaded {len(self.reviews_df)} reviews from {len(unique_users)} users and {len(unique_items)} products")
    
    def train(self):
        """Train collaborative and content-based models"""
        if self.reviews_df is None or self.products_df is None:
            raise ValueError("Data not prepared. Call prepare_data() first.")
        
        # Build user-product purchase/rating matrix (weight recent purchases higher)
        n_users = len(self.user_ids_map)
        n_items = len(self.item_ids_map)
        
        # Calculate time-based weights
        if 'timestamp' in self.reviews_df.columns:
            max_time = self.reviews_df['timestamp'].max()
            self.reviews_df['time_weight'] = 1.0 + 0.5 * (self.reviews_df['timestamp'] - max_time) / (max_time + 1)
        else:
            self.reviews_df['time_weight'] = 1.0
        
        # Weight rating by time and purchase verification
        self.reviews_df['weighted_rating'] = self.reviews_df['rating'] * self.reviews_df['time_weight']
        if 'verified_purchase' in self.reviews_df.columns:
            self.reviews_df['weighted_rating'] *= (1.0 + 0.3 * self.reviews_df['verified_purchase'])
        
        rows = [self.user_ids_map[uid] for uid in self.reviews_df['user_id']]
        cols = [self.item_ids_map[pid] for pid in self.reviews_df['product_id']]
        values = self.reviews_df['weighted_rating'].values
        
        self.user_item_matrix = csr_matrix((values, (rows, cols)), shape=(n_users, n_items))
        
        # Compute item-item similarity
        item_similarity_matrix = cosine_similarity(self.user_item_matrix.T)
        self.item_item_sim = csr_matrix(item_similarity_matrix)
        
        # Content-based: TF-IDF on description, category, brand
        self.products_df['content'] = (
            self.products_df['category'].fillna('') + ' ' +
            self.products_df['brand'].fillna('') + ' ' +
            self.products_df['description'].fillna('')
        )
        
        self.tfidf_vectorizer = TfidfVectorizer(max_features=500, stop_words='english', ngram_range=(1, 2))
        self.product_tfidf = self.tfidf_vectorizer.fit_transform(self.products_df['content'])
        
        print(f"Trained product recommender: {n_users} users, {n_items} products")
    
    def recommend(self, user_id: int, n: int = 20, category: str = None, user_preferences: dict = None) -> list:
        """Generate recommendations for a user"""
        if self.user_item_matrix is None:
            raise ValueError("Model not trained. Call train() first.")
        
        user_preferences = user_preferences or {}
        # Extract from flat structure
        preferred_categories = user_preferences.get("preferred_categories", [])
        print(f"[DEBUG PRODUCTS] user_id: {user_id}, user_preferences: {user_preferences}")
        print(f"[DEBUG PRODUCTS] preferred_categories extracted: {preferred_categories}")
        
        if user_id not in self.user_ids_map:
            return self._get_popular_products(n, category, preferred_categories=preferred_categories)
        
        user_idx = self.user_ids_map[user_id]
        user_purchases = self.user_item_matrix[user_idx].toarray().flatten()
        
        # Collaborative filtering
        cf_scores = np.zeros(len(self.item_ids_map))
        purchased_items = np.where(user_purchases > 0)[0]
        
        if len(purchased_items) > 0:
            for item_idx in range(len(self.item_ids_map)):
                if user_purchases[item_idx] > 0:
                    continue
                similarities = self.item_item_sim[item_idx, purchased_items].toarray().flatten()
                purchases = user_purchases[purchased_items]
                if similarities.sum() > 0:
                    cf_scores[item_idx] = np.dot(similarities, purchases) / (similarities.sum() + 1e-6)
        
        # Content-based filtering
        user_purchased_products = self.reviews_df[self.reviews_df['user_id'] == user_id]['product_id'].values
        
        # Create content scores aligned with item_ids_map
        content_scores_full = np.zeros(len(self.products_df))
        
        if len(user_purchased_products) > 0:
            liked_products = self.reviews_df[
                (self.reviews_df['user_id'] == user_id) & 
                (self.reviews_df['rating'] >= 4)
            ]['product_id'].values
            
            if len(liked_products) > 0:
                liked_indices = [self.products_df[self.products_df['product_id'] == pid].index[0] 
                               for pid in liked_products if pid in self.products_df['product_id'].values]
                if len(liked_indices) > 0:
                    user_profile = np.asarray(self.product_tfidf[liked_indices].mean(axis=0))
                    content_scores_full = cosine_similarity(user_profile, self.product_tfidf).flatten()
                else:
                    content_scores_full = np.zeros(len(self.products_df))
            else:
                content_scores_full = np.zeros(len(self.products_df))
        else:
            content_scores_full = np.ones(len(self.products_df)) * 0.5
        
        # Map content scores to match cf_scores dimensions (only items in item_ids_map)
        content_scores = np.zeros(len(self.item_ids_map))
        for product_id, item_idx in self.item_ids_map.items():
            product_df_idx = self.products_df[self.products_df['product_id'] == product_id].index
            if len(product_df_idx) > 0:
                content_scores[item_idx] = content_scores_full[product_df_idx[0]]
        
        # Normalize scores
        if cf_scores.max() > 0:
            cf_scores = cf_scores / (cf_scores.max() + 1e-6)
        if content_scores.max() > 0:
            content_scores = content_scores / (content_scores.max() + 1e-6)
        
        # Hybrid combination
        final_scores = self.alpha * cf_scores + self.beta * content_scores
        
        # Filter by category preferences first
        filtered_products_df = self.products_df.copy()
        if preferred_categories:
            # Only keep products that match preferred categories
            filtered_products_df = filtered_products_df[
                filtered_products_df['category'].apply(
                    lambda prod_cat: any(
                        pref.lower() in str(prod_cat).lower() or str(prod_cat).lower() in pref.lower() 
                        for pref in preferred_categories
                    )
                )
            ]
            print(f"[DEBUG PRODUCTS] Filtered to {len(filtered_products_df)} products matching {preferred_categories}")
        
        # Build scores dict from filtered products
        scores_dict = {}
        for idx, row in filtered_products_df.iterrows():
            product_id = row['product_id']
            if product_id in self.item_ids_map:
                if category is None or row['category'] == category:
                    item_idx = self.item_ids_map[product_id]
                    if item_idx < len(final_scores):
                        score = final_scores[item_idx]
                        # Boost matching products
                        if preferred_categories:
                            score *= 1.2
                        scores_dict[product_id] = score
        
        # Filter out already purchased
        user_purchased_set = set(user_purchased_products)
        scores_dict = {pid: score for pid, score in scores_dict.items() 
                      if pid not in user_purchased_set}
        
        top_products = sorted(scores_dict.items(), key=lambda x: x[1], reverse=True)[:n]
        
        recommendations = []
        for product_id, score in top_products:
            product = self.products_df[self.products_df['product_id'] == product_id].iloc[0]
            recommendations.append({
                'item_id': int(product_id),
                'name': product['name'],
                'category': product['category'],
                'brand': product.get('brand', 'Unknown'),
                'price': float(product.get('price', 0)),
                'rating': float(product.get('rating', 0)),
                'description': product.get('description', ''),
                'score': float(score),
                'domain': 'products'
            })
        
        return recommendations
    
    def _get_popular_products(self, n: int, category: str = None, preferred_categories: list = None) -> list:
        """Get popular products for cold start"""
        preferred_categories = preferred_categories or []
        products = self.products_df.copy()
        
        if category:
            products = products[products['category'] == category]
        elif preferred_categories:
            # Filter by preferred categories
            filtered_products = products[
                products['category'].apply(
                    lambda x: any(cat.lower() in str(x).lower() or str(x).lower() in cat.lower() for cat in preferred_categories)
                )
            ]
            if len(filtered_products) >= n:
                products = filtered_products
            else:
                # Mix preferred with other popular products
                other_products = products[~products['product_id'].isin(filtered_products['product_id'])]
                products = pd.concat([filtered_products, other_products])
        
        popular = products.nlargest(min(n, len(products)), 'rating')
        return [{
            'item_id': int(row['product_id']),
            'name': row['name'],
            'category': row['category'],
            'brand': row.get('brand', 'Unknown'),
            'price': float(row.get('price', 0)),
            'rating': float(row.get('rating', 0)),
            'description': row.get('description', ''),
            'score': float(row.get('rating', 0)) / 5.0,
            'domain': 'products'
        } for _, row in popular.iterrows()]
    
    def save_model(self, path: str):
        """Save trained model"""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            pickle.dump({
                'user_item_matrix': self.user_item_matrix,
                'item_item_sim': self.item_item_sim,
                'tfidf_vectorizer': self.tfidf_vectorizer,
                'product_tfidf': self.product_tfidf,
                'user_ids_map': self.user_ids_map,
                'item_ids_map': self.item_ids_map,
                'products_df': self.products_df,
                'reviews_df': self.reviews_df,
                'alpha': self.alpha,
                'beta': self.beta
            }, f)
        print(f"Saved product recommender to {path}")
    
    def load_model(self, path: str):
        """Load trained model"""
        with open(path, 'rb') as f:
            model_data = pickle.load(f)
            self.user_item_matrix = model_data['user_item_matrix']
            self.item_item_sim = model_data['item_item_sim']
            self.tfidf_vectorizer = model_data['tfidf_vectorizer']
            self.product_tfidf = model_data['product_tfidf']
            self.user_ids_map = model_data['user_ids_map']
            self.item_ids_map = model_data['item_ids_map']
            self.products_df = model_data['products_df']
            self.reviews_df = model_data['reviews_df']
            self.alpha = model_data.get('alpha', 0.6)
            self.beta = model_data.get('beta', 0.4)
        print(f"Loaded product recommender from {path}")

