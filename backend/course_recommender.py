"""
Course Recommendation Engine - Content-based + RL-aware Topic Balancing
"""
import pickle
import os
import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import warnings
warnings.filterwarnings('ignore')

class CourseRecommender:
    """Content-based course recommendation with RL topic balancing"""
    
    def __init__(self):
        self.enrollments_df = None
        self.courses_df = None
        self.tfidf_vectorizer = None
        self.course_tfidf = None
        self.interaction_tracker = None  # Will be set from outside
    
    def prepare_data(self, enrollments_csv: str, courses_csv: str):
        """Load and prepare training data"""
        self.enrollments_df = pd.read_csv(enrollments_csv)
        self.courses_df = pd.read_csv(courses_csv)
        
        print(f"Loaded {len(self.enrollments_df)} enrollments and {len(self.courses_df)} courses")
    
    def train(self):
        """Train content-based model"""
        if self.enrollments_df is None or self.courses_df is None:
            raise ValueError("Data not prepared. Call prepare_data() first.")
        
        # Content-based: TF-IDF on topics, descriptions, prerequisites
        self.courses_df['content'] = (
            self.courses_df['topic'].fillna('') + ' ' +
            self.courses_df['description'].fillna('') + ' ' +
            self.courses_df.get('prerequisites', pd.Series('')).fillna('')
        )
        
        self.tfidf_vectorizer = TfidfVectorizer(max_features=500, stop_words='english', ngram_range=(1, 2))
        self.course_tfidf = self.tfidf_vectorizer.fit_transform(self.courses_df['content'])
        
        print(f"Trained course recommender: {len(self.courses_df)} courses")
    
    def recommend(self, user_id: int, n: int = 20, topic: str = None, level: str = None, interaction_tracker=None, user_preferences: dict = None) -> list:
        """Generate recommendations with RL topic balancing"""
        if self.course_tfidf is None:
            raise ValueError("Model not trained. Call train() first.")
        
        user_preferences = user_preferences or {}
        # Extract from flat structure
        learning_topics = user_preferences.get("learning_topics", [])
        print(f"[DEBUG] Course recommender - user_id: {user_id}, learning_topics: {learning_topics}")
        
        # FILTER BY LEARNING TOPICS FIRST if preferences exist
        filtered_courses_df = self.courses_df.copy()
        if learning_topics:
            # Only keep courses that match user's learning topics
            filtered_courses_df = filtered_courses_df[
                filtered_courses_df['topic'].apply(
                    lambda course_topic: any(
                        pref.lower() in str(course_topic).lower() or str(course_topic).lower() in pref.lower() 
                        for pref in learning_topics
                    )
                )
            ]
            print(f"[DEBUG] Filtered to {len(filtered_courses_df)} courses matching {learning_topics}")
            
            if len(filtered_courses_df) == 0:
                print(f"[DEBUG] WARNING: No courses found matching {learning_topics}, returning empty list")
                return []
        
        # Get user enrollment history
        user_enrollments = self.enrollments_df[self.enrollments_df['user_id'] == user_id]['course_id'].values if len(self.enrollments_df) > 0 else []
        
        # Build user profile from enrolled courses
        if len(user_enrollments) > 0:
            enrolled_indices = [self.courses_df[self.courses_df['course_id'] == cid].index[0] 
                              for cid in user_enrollments if cid in self.courses_df['course_id'].values]
            if len(enrolled_indices) > 0:
                user_profile = np.asarray(self.course_tfidf[enrolled_indices].mean(axis=0))
                base_scores = cosine_similarity(user_profile, self.course_tfidf).flatten()
            else:
                base_scores = np.ones(len(filtered_courses_df)) * 0.5
        else:
            base_scores = np.ones(len(filtered_courses_df)) * 0.5
        
        # Difficulty progression: recommend next level up
        if len(user_enrollments) > 0:
            enrolled_courses = self.courses_df[self.courses_df['course_id'].isin(user_enrollments)]
            if len(enrolled_courses) > 0:
                completed_levels = enrolled_courses['level'].unique()
                level_priority = {'Beginner': 1, 'Intermediate': 2, 'Advanced': 3}
                max_level = max([level_priority.get(level, 1) for level in completed_levels])
                next_level_priority = max_level + 1 if max_level < 3 else 3
                
                # Boost courses at next level
                for idx, course in self.courses_df.iterrows():
                    course_level = level_priority.get(course['level'], 1)
                    if course_level == next_level_priority:
                        base_scores[idx] *= 1.3
                    elif course_level > next_level_priority:
                        base_scores[idx] *= 0.7
        
        # RL Topic Rebalancing
        if interaction_tracker:
            recent_interactions = interaction_tracker.get_user_interactions(
                user_id, domain='courses', recent_only=True
            )
            
            # Build topic boost/penalty map
            topic_weights = {}
            all_topics = self.courses_df['topic'].unique()
            for t in all_topics:
                topic_weights[t] = 1.0  # Default weight
            
            for interaction in recent_interactions:
                if interaction['item_id'] in self.courses_df['course_id'].values:
                    course = self.courses_df[self.courses_df['course_id'] == interaction['item_id']].iloc[0]
                    course_topic = course['topic']
                    
                    if interaction['interaction_type'] == 'like' or interaction['interaction_type'] == 'enroll':
                        topic_weights[course_topic] = topic_weights.get(course_topic, 1.0) + 0.5
                    elif interaction['interaction_type'] == 'dislike':
                        topic_weights[course_topic] = topic_weights.get(course_topic, 1.0) - 0.3
                    elif interaction['interaction_type'] == 'pass':
                        topic_weights[course_topic] = topic_weights.get(course_topic, 1.0) - 0.1
            
            # Apply topic weights
            for idx, course in self.courses_df.iterrows():
                topic = course['topic']
                weight = topic_weights.get(topic, 1.0)
                base_scores[idx] *= max(0.1, weight)  # Minimum weight to maintain diversity
        
        # Normalize scores
        if base_scores.max() > 0:
            base_scores = base_scores / (base_scores.max() + 1e-6)
        
        # Filter by topic and level (preferences already filtered above)
        scores_dict = {}
        print(f"[DEBUG] About to iterate through {len(filtered_courses_df)} filtered courses, topic={topic}, level={level}")
        for idx, course in filtered_courses_df.iterrows():
            # Only apply topic/level filters if they're explicitly requested AND we didn't already filter by preferences
            if topic and not learning_topics and course['topic'] != topic:
                print(f"[DEBUG] Skipping {course['title']} - topic filter")
                continue
            if level and course['level'] != level:
                print(f"[DEBUG] Skipping {course['title']} - level filter")
                continue
            
            course_topic = str(course['topic'])
            course_id = course['course_id']
            # Get score from original index in self.courses_df
            try:
                original_idx = self.courses_df[self.courses_df['course_id'] == course_id].index[0]
                score = base_scores[original_idx] if len(base_scores) == len(self.courses_df) else base_scores[idx]
                
                # Boost matching courses
                if learning_topics:
                    score *= 1.2
                    print(f"[DEBUG] ✓ ADDED: '{course['title']}' (topic: {course_topic}, score: {score:.3f})")
                
                scores_dict[course_id] = score
            except Exception as e:
                print(f"[DEBUG] ERROR processing {course['title']}: {e}")
        
        # Filter out already enrolled
        user_enrolled_set = set(user_enrollments)
        scores_dict = {cid: score for cid, score in scores_dict.items() 
                      if cid not in user_enrolled_set}
        
        print(f"[DEBUG] scores_dict has {len(scores_dict)} courses after filtering enrolled")
        
        top_courses = sorted(scores_dict.items(), key=lambda x: x[1], reverse=True)[:n]
        
        print(f"[DEBUG] Returning {len(top_courses)} course recommendations")
        
        recommendations = []
        for course_id, score in top_courses:
            course = self.courses_df[self.courses_df['course_id'] == course_id].iloc[0]
            recommendations.append({
                'item_id': int(course_id),
                'title': course['title'],
                'instructor': course.get('instructor', 'Unknown'),
                'topic': course['topic'],
                'level': course['level'],
                'duration': float(course.get('duration', 0)),
                'rating': float(course.get('rating', 0)),
                'description': course.get('description', ''),
                'prerequisites': course.get('prerequisites', 'None'),
                'score': float(score),
                'domain': 'courses'
            })
        
        return recommendations
    
    def save_model(self, path: str):
        """Save trained model"""
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            pickle.dump({
                'tfidf_vectorizer': self.tfidf_vectorizer,
                'course_tfidf': self.course_tfidf,
                'courses_df': self.courses_df,
                'enrollments_df': self.enrollments_df
            }, f)
        print(f"Saved course recommender to {path}")
    
    def load_model(self, path: str):
        """Load trained model"""
        with open(path, 'rb') as f:
            model_data = pickle.load(f)
            self.tfidf_vectorizer = model_data['tfidf_vectorizer']
            self.course_tfidf = model_data['course_tfidf']
            self.courses_df = model_data['courses_df']
            self.enrollments_df = model_data['enrollments_df']
        print(f"Loaded course recommender from {path}")

