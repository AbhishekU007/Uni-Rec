"""
Unified Recommendation Engine - Cross-domain aggregation with RL
"""
import json
import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Optional, Any
import warnings
warnings.filterwarnings('ignore')

class InteractionTracker:
    """Tracks user interactions and applies reinforcement learning boosts"""
    
    def __init__(self, interactions_file: str):
        self.interactions_file = interactions_file
        self.interactions = self._load_interactions()
    
    def _load_interactions(self) -> List[Dict[str, Any]]:
        """Load interactions from JSON file"""
        os.makedirs(os.path.dirname(self.interactions_file), exist_ok=True)
        if os.path.exists(self.interactions_file):
            with open(self.interactions_file, 'r') as f:
                return json.load(f)
        return []
    
    def _save_interactions(self):
        """Save interactions to JSON file"""
        os.makedirs(os.path.dirname(self.interactions_file), exist_ok=True)
        with open(self.interactions_file, 'w') as f:
            json.dump(self.interactions, f, indent=2)
    
    def log_interaction(self, user_id: int, item_id: int, domain: str, 
                       interaction_type: str, value: float = 1.0, 
                       metadata: Optional[Dict] = None):
        """Log a user interaction"""
        interaction = {
            "user_id": user_id,
            "item_id": item_id,
            "domain": domain,
            "interaction_type": interaction_type,
            "value": value,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        }
        self.interactions.append(interaction)
        self._save_interactions()
    
    def get_user_interactions(self, user_id: int, domain: Optional[str] = None, 
                            recent_only: bool = False) -> List[Dict[str, Any]]:
        """Get interaction history for a user"""
        filtered = [i for i in self.interactions if i['user_id'] == user_id]
        
        if domain:
            filtered = [i for i in filtered if i['domain'] == domain]
        
        if recent_only:
            # Only interactions from last 30 days
            cutoff = datetime.now() - timedelta(days=30)
            filtered = [i for i in filtered 
                       if datetime.fromisoformat(i['timestamp']) > cutoff]
        
        # Sort by timestamp (newest first)
        filtered.sort(key=lambda x: x['timestamp'], reverse=True)
        return filtered
    
    def apply_reinforcement_boost(self, recommendations: List[Dict[str, Any]], 
                                  user_id: int, domain: str) -> List[Dict[str, Any]]:
        """Apply RL boosts to recommendations based on interaction history"""
        interactions = self.get_user_interactions(user_id, domain=domain, recent_only=True)
        
        if not interactions:
            return recommendations
        
        # Create interaction lookup
        interaction_map = {}
        for interaction in interactions:
            item_id = interaction['item_id']
            interaction_type = interaction['interaction_type']
            value = interaction['value']
            timestamp = datetime.fromisoformat(interaction['timestamp'])
            
            # Calculate time decay (exponential decay over 30 days)
            days_ago = (datetime.now() - timestamp).days
            time_weight = np.exp(-days_ago / 30.0)
            
            if item_id not in interaction_map:
                interaction_map[item_id] = {
                    'boost': 0.0,
                    'count': 0
                }
            
            # Calculate boost based on interaction type
            if interaction_type == 'like':
                boost = 0.8 * time_weight
            elif interaction_type == 'dislike':
                boost = -0.8 * time_weight
            elif interaction_type == 'pass':
                boost = -0.3 * time_weight
            elif interaction_type == 'purchase' or interaction_type == 'enroll':
                boost = 1.0 * time_weight
            elif interaction_type == 'rating':
                # Normalize rating to [-1, 1] (assuming 1-5 scale)
                normalized = (value - 3.0) / 2.0
                boost = normalized * 0.8 * time_weight
            elif interaction_type == 'click' or interaction_type == 'save':
                boost = 0.2 * time_weight
            else:
                boost = 0.0
            
            interaction_map[item_id]['boost'] += boost
            interaction_map[item_id]['count'] += 1
        
        # Apply boosts to recommendations
        boosted_recs = []
        for rec in recommendations:
            item_id = rec.get('item_id')
            base_score = rec.get('score', 0.0)
            
            if item_id in interaction_map:
                boost = interaction_map[item_id]['boost']
                new_score = base_score + boost
                new_score = max(0.0, min(1.0, new_score))  # Clamp to [0, 1]
                
                rec_copy = rec.copy()
                rec_copy['score'] = new_score
                rec_copy['rl_boost'] = boost
                boosted_recs.append(rec_copy)
            else:
                boosted_recs.append(rec)
        
        # Re-sort by updated score
        boosted_recs.sort(key=lambda x: x.get('score', 0), reverse=True)
        return boosted_recs
    
    def compute_stats(self, user_id: int) -> Dict[str, Any]:
        """Compute interaction statistics for a user"""
        interactions = self.get_user_interactions(user_id)
        
        stats = {
            'total_interactions': len(interactions),
            'by_domain': {},
            'by_type': {},
            'recent_interactions': len([i for i in interactions 
                                       if datetime.fromisoformat(i['timestamp']) > 
                                       datetime.now() - timedelta(days=7)])
        }
        
        for interaction in interactions:
            domain = interaction['domain']
            inter_type = interaction['interaction_type']
            
            stats['by_domain'][domain] = stats['by_domain'].get(domain, 0) + 1
            stats['by_type'][inter_type] = stats['by_type'].get(inter_type, 0) + 1
        
        return stats


class UnifiedRecommender:
    """Aggregates recommendations across all domains"""
    
    def __init__(self, movie_recommender, product_recommender, 
                 music_recommender, course_recommender, interaction_tracker):
        self.movie_recommender = movie_recommender
        self.product_recommender = product_recommender
        self.music_recommender = music_recommender
        self.course_recommender = course_recommender
        self.interaction_tracker = interaction_tracker
    
    def _sanitize_recommendations(self, recommendations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Sanitize recommendations to remove NaN and inf values"""
        sanitized = []
        for rec in recommendations:
            rec_copy = rec.copy()
            # Replace any NaN or inf values with 0
            for key, value in rec_copy.items():
                if isinstance(value, float):
                    if np.isnan(value) or np.isinf(value):
                        rec_copy[key] = 0.0
            sanitized.append(rec_copy)
        return sanitized
    
    def recommend(self, user_id: int, n_per_domain: int = 10, user_preferences: dict = None) -> List[Dict[str, Any]]:
        """Get unified recommendations across all domains"""
        all_recommendations = []
        user_preferences = user_preferences or {}
        
        # Get recommendations from each domain
        try:
            movies = self.movie_recommender.recommend(user_id, n=n_per_domain, user_preferences=user_preferences)
            movies = self.interaction_tracker.apply_reinforcement_boost(movies, user_id, 'movies')
            movies = self._sanitize_recommendations(movies)
            all_recommendations.extend(movies)
        except Exception as e:
            import traceback
            print(f"Error getting movie recommendations for user {user_id}: {e}")
            print(traceback.format_exc())
            # Continue with other domains even if one fails
        
        try:
            products = self.product_recommender.recommend(user_id, n=n_per_domain, user_preferences=user_preferences)
            products = self.interaction_tracker.apply_reinforcement_boost(products, user_id, 'products')
            products = self._sanitize_recommendations(products)
            all_recommendations.extend(products)
        except Exception as e:
            import traceback
            print(f"Error getting product recommendations for user {user_id}: {e}")
            print(traceback.format_exc())
            # Continue with other domains
        
        try:
            music = self.music_recommender.recommend(user_id, n=n_per_domain, user_preferences=user_preferences)
            music = self.interaction_tracker.apply_reinforcement_boost(music, user_id, 'music')
            music = self._sanitize_recommendations(music)
            all_recommendations.extend(music)
        except Exception as e:
            import traceback
            print(f"Error getting music recommendations for user {user_id}: {e}")
            print(traceback.format_exc())
            # Continue with other domains
        
        try:
            courses = self.course_recommender.recommend(user_id, n=n_per_domain, user_preferences=user_preferences, interaction_tracker=self.interaction_tracker)
            courses = self.interaction_tracker.apply_reinforcement_boost(courses, user_id, 'courses')
            courses = self._sanitize_recommendations(courses)
            all_recommendations.extend(courses)
        except Exception as e:
            import traceback
            print(f"Error getting course recommendations for user {user_id}: {e}")
            print(traceback.format_exc())
            # Continue with other domains
        
        # Sort by score
        all_recommendations.sort(key=lambda x: x.get('score', 0), reverse=True)
        
        # Return empty list if no recommendations, but log a warning
        if len(all_recommendations) == 0:
            print(f"Warning: No recommendations generated for user {user_id}")
        
        return all_recommendations
    
    def get_domain_recommendations(self, user_id: int, domain: str, n: int = 20, user_preferences: dict = None) -> List[Dict[str, Any]]:
        """Get recommendations for a specific domain"""
        try:
            user_preferences = user_preferences or {}
            
            if domain == 'movies':
                recs = self.movie_recommender.recommend(user_id, n=n, user_preferences=user_preferences)
            elif domain == 'products':
                recs = self.product_recommender.recommend(user_id, n=n, user_preferences=user_preferences)
            elif domain == 'music':
                recs = self.music_recommender.recommend(user_id, n=n, user_preferences=user_preferences)
            elif domain == 'courses':
                recs = self.course_recommender.recommend(user_id, n=n, user_preferences=user_preferences, interaction_tracker=self.interaction_tracker)
            else:
                return []
            
            # Apply RL boosts and sanitize
            recs = self.interaction_tracker.apply_reinforcement_boost(recs, user_id, domain)
            recs = self._sanitize_recommendations(recs)
            return recs
        except Exception as e:
            import traceback
            error_msg = f"Error getting {domain} recommendations for user {user_id}: {str(e)}"
            print(error_msg)
            print(traceback.format_exc())
            raise Exception(error_msg)

