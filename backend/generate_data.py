"""
Generate realistic sample data for all 4 domains
"""
import pandas as pd
import numpy as np
import os
import random
from datetime import datetime, timedelta

# Set random seed for reproducibility
np.random.seed(42)
random.seed(42)

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
os.makedirs(DATA_DIR, exist_ok=True)

# Movie data - Only genres available in user preferences
MOVIE_GENRES = ["Action", "Drama", "Comedy", "Sci-Fi", "Horror", "Romance", "Thriller", "Documentary"]
MOVIE_DIRECTORS = [
    "Christopher Nolan", "Steven Spielberg", "Quentin Tarantino", "Martin Scorsese",
    "Ridley Scott", "Denis Villeneuve", "James Cameron", "David Fincher",
    "Christopher McQuarrie", "Taika Waititi", "Bong Joon-ho", "Greta Gerwig"
]
MOVIE_CAST = [
    "Tom Hanks", "Leonardo DiCaprio", "Robert Downey Jr.", "Scarlett Johansson",
    "Meryl Streep", "Christian Bale", "Brad Pitt", "Jennifer Lawrence",
    "Denzel Washington", "Emma Stone", "Ryan Gosling", "Cate Blanchett"
]

MOVIE_TITLES = [
    "The Matrix", "Inception", "Interstellar", "Blade Runner 2049", "Dune",
    "The Dark Knight", "Pulp Fiction", "Forrest Gump", "Titanic", "Avatar",
    "Parasite", "Mad Max: Fury Road", "The Revenant", "1917", "Joker",
    "Get Out", "Hereditary", "The Conjuring", "Scream", "A Quiet Place",
    "The Notebook", "Pride and Prejudice", "Titanic", "La La Land", "Before Sunrise",
    "The Godfather", "Goodfellas", "Scarface", "Heat", "The Departed"
] * 20  # Repeat to get enough titles

def generate_movies(n=500):
    """Generate movie data"""
    movies = []
    for i in range(1, n + 1):
        genres = random.sample(MOVIE_GENRES, random.randint(1, 3))
        title = random.choice(MOVIE_TITLES) + f" {random.randint(1990, 2024)}"
        movies.append({
            'movie_id': i,
            'title': title,
            'genres': ', '.join(genres),
            'cast': ', '.join(random.sample(MOVIE_CAST, random.randint(2, 4))),
            'director': random.choice(MOVIE_DIRECTORS),
            'year': random.randint(1990, 2024),
            'rating': round(np.random.normal(3.8, 0.8), 2),
            'description': f"A captivating story about {random.choice(['adventure', 'love', 'mystery', 'heroism', 'redemption'])}."
        })
    return pd.DataFrame(movies)

# Product data - Only categories available in user preferences
PRODUCT_CATEGORIES = ["Electronics", "Books", "Clothing", "Home & Kitchen", "Sports", "Beauty", "Health"]
BRANDS = {
    "Electronics": ["Apple", "Samsung", "Sony", "LG", "Dell"],
    "Books": ["Penguin", "HarperCollins", "Random House", "Scholastic"],
    "Clothing": ["Nike", "Adidas", "Zara", "H&M", "Levi's"],
    "Home & Kitchen": ["IKEA", "KitchenAid", "Dyson", "Philips"],
    "Sports": ["Nike", "Adidas", "Under Armour", "Reebok"],
    "Beauty": ["L'Oreal", "Maybelline", "MAC", "Sephora"],
    "Health": ["Fitbit", "Garmin", "NordicTrack"]
}

PRODUCT_NAMES = [
    "Wireless Headphones", "Laptop Stand", "Coffee Maker", "Running Shoes",
    "Smart Watch", "Yoga Mat", "Bluetooth Speaker", "Tablet Case",
    "Desk Lamp", "Water Bottle", "Backpack", "Keyboard", "Mouse",
    "Monitor Stand", "Phone Case", "Power Bank", "USB Cable"
] * 30

def generate_products(n=400):
    """Generate product data"""
    products = []
    for i in range(1, n + 1):
        category = random.choice(PRODUCT_CATEGORIES)
        brands_list = BRANDS.get(category, ["Generic"])
        products.append({
            'product_id': i,
            'name': random.choice(PRODUCT_NAMES) + f" {random.choice(['Pro', 'Premium', 'Basic', 'Elite', ''])}",
            'category': category,
            'brand': random.choice(brands_list),
            'price': round(np.random.lognormal(np.log(50), 1), 2),
            'rating': round(np.random.normal(4.2, 0.6), 2),
            'description': f"High-quality {category.lower()} product with excellent features."
        })
    return pd.DataFrame(products)

# Music data
MUSIC_GENRES = ["Pop", "Rock", "Hip-Hop", "Electronic", "Jazz", "Classical", "Indie", "R&B", "Country"]
ARTISTS = [
    "Taylor Swift", "The Weeknd", "Dua Lipa", "Billie Eilish", "Ed Sheeran",
    "Drake", "Ariana Grande", "The Beatles", "Queen", "Beyoncé",
    "Kendrick Lamar", "Post Malone", "Bruno Mars", "Harry Styles", "Olivia Rodrigo",
    "Lana Del Rey", "Frank Ocean", "Tame Impala", "Arctic Monkeys", "Radiohead"
] * 5

TRACK_TITLES = [
    "Midnight Dreams", "Electric Pulse", "Sunset Boulevard", "Ocean Waves",
    "City Lights", "Dancing in Rain", "Summer Nights", "Winter Blues",
    "Starlight", "Moonbeam", "Thunder", "Lightning", "Aurora", "Nebula"
] * 50

def generate_tracks(n=600):
    """Generate music track data"""
    tracks = []
    for i in range(1, n + 1):
        genre = random.choice(MUSIC_GENRES)
        tracks.append({
            'track_id': i,
            'title': random.choice(TRACK_TITLES),
            'artist': random.choice(ARTISTS),
            'album': random.choice(TRACK_TITLES) + " Album",
            'genre': genre,
            'duration': random.randint(180, 360),  # 3-6 minutes
            'tempo': random.randint(60, 180),
            'energy': round(np.random.uniform(0.3, 1.0), 2),
            'valence': round(np.random.uniform(0.2, 0.9), 2),
            'acousticness': round(np.random.uniform(0.0, 0.8), 2),
            'danceability': round(np.random.uniform(0.3, 0.95), 2),
            'year': random.randint(2010, 2024)
        })
    return pd.DataFrame(tracks)

# Course data - Only topics available in user preferences
COURSE_TOPICS = ["Programming", "Data Science", "Business", "Design", "Marketing", "Photography", "Languages"]
INSTRUCTORS = [
    "Dr. Sarah Johnson", "Prof. Michael Chen", "Dr. Emily Rodriguez", "Prof. James Wilson",
    "Dr. Lisa Anderson", "Prof. David Martinez", "Dr. Jennifer Brown", "Prof. Robert Taylor"
]
LEVELS = ["Beginner", "Intermediate", "Advanced"]

# Map course titles to their correct topics
COURSE_TITLES_BY_TOPIC = {
    "Programming": [
        "Introduction to Python", "JavaScript for Beginners", "Advanced React Development",
        "Web Development Bootcamp", "Java Programming Fundamentals", "C++ Mastery",
        "iOS App Development", "Android Development with Kotlin", "Full Stack JavaScript",
        "Python for Data Analysis", "Advanced Algorithm Design", "Software Engineering Principles"
    ],
    "Data Science": [
        "Machine Learning Fundamentals", "Data Analytics with SQL", "Deep Learning with TensorFlow",
        "Statistical Analysis", "Big Data Processing", "Data Visualization with Tableau",
        "Python for Data Science", "Natural Language Processing", "Computer Vision Basics"
    ],
    "Business": [
        "Business Analytics", "Strategic Management", "Entrepreneurship 101",
        "Financial Accounting", "Project Management Essentials", "Business Communication",
        "Leadership Development", "Marketing Management", "Operations Management"
    ],
    "Design": [
        "UI/UX Design Masterclass", "Graphic Design Fundamentals", "Product Design Thinking",
        "Adobe Photoshop Mastery", "Figma for Beginners", "Typography Essentials",
        "Brand Identity Design", "Motion Graphics", "User Experience Research"
    ],
    "Marketing": [
        "Digital Marketing Strategy", "Social Media Marketing", "Content Marketing Mastery",
        "SEO Optimization", "Email Marketing Excellence", "Marketing Analytics",
        "Influencer Marketing", "Brand Strategy", "Growth Hacking Techniques"
    ],
    "Photography": [
        "Photography Essentials", "Portrait Photography", "Landscape Photography Mastery",
        "Photo Editing with Lightroom", "Wildlife Photography", "Commercial Photography",
        "Street Photography", "Night Photography Techniques", "Drone Photography"
    ],
    "Languages": [
        "Spanish for Travelers", "French for Beginners", "Mandarin Chinese Basics",
        "Japanese Language Fundamentals", "German Conversation", "Italian for Tourists",
        "Arabic Reading and Writing", "Portuguese Essentials", "Korean Language Basics"
    ]
}

def generate_courses(n=200):
    """Generate course data with matching titles and topics"""
    courses = []
    # Calculate how many courses per topic
    courses_per_topic = n // len(COURSE_TOPICS)
    extra_courses = n % len(COURSE_TOPICS)
    
    for topic_idx, topic in enumerate(COURSE_TOPICS):
        # Determine number of courses for this topic
        num_courses = courses_per_topic + (1 if topic_idx < extra_courses else 0)
        titles = COURSE_TITLES_BY_TOPIC[topic]
        
        for _ in range(num_courses):
            level = random.choice(LEVELS)
            courses.append({
                'course_id': len(courses) + 1,
                'title': random.choice(titles),
                'instructor': random.choice(INSTRUCTORS),
                'topic': topic,  # Now correctly matched to title
                'level': level,
                'duration': random.randint(5, 50),  # hours
                'rating': round(np.random.normal(4.5, 0.5), 2),
                'description': f"Comprehensive {level.lower()} course on {topic.lower()}.",
                'prerequisites': random.choice(["None", "Basic knowledge recommended", f"Previous {topic} experience"])
            })
    
    return pd.DataFrame(courses)

def generate_interactions(df, user_ids, item_col, rating_col='rating'):
    """Generate user-item interactions"""
    interactions = []
    for user_id in user_ids:
        # Each user interacts with 10-50 items
        n_interactions = random.randint(10, 50)
        items = df.sample(n=min(n_interactions, len(df)))[item_col].values
        
        for item_id in items:
            rating = round(np.random.normal(3.5, 1.0), 2)
            rating = max(1.0, min(5.0, rating))
            
            timestamp = datetime.now() - timedelta(days=random.randint(0, 365))
            
            interaction = {
                'user_id': user_id,
                item_col: item_id,
                'rating': rating,
                'timestamp': int(timestamp.timestamp())
            }
            
            # Add domain-specific fields
            if item_col == 'product_id':
                interaction['verified_purchase'] = random.choice([True, False])
            
            if item_col == 'track_id':
                interaction['play_count'] = random.randint(1, 100)
                interaction['last_played'] = timestamp.isoformat()
            
            if item_col == 'course_id':
                interaction['enrollment_date'] = timestamp.isoformat()
                interaction['completion_status'] = random.choice(['completed', 'in_progress', 'not_started'])
                interaction['progress'] = random.randint(0, 100) if interaction['completion_status'] != 'not_started' else 0
            
            interactions.append(interaction)
    
    return pd.DataFrame(interactions)

def main():
    """Generate all data files"""
    print("Generating sample data for UniRec...")
    
    # Generate base data
    print("Generating movies...")
    movies_df = generate_movies(500)
    movies_df.to_csv(os.path.join(DATA_DIR, "movies.csv"), index=False)
    print(f"Generated {len(movies_df)} movies")
    
    print("Generating products...")
    products_df = generate_products(400)
    products_df.to_csv(os.path.join(DATA_DIR, "products.csv"), index=False)
    print(f"Generated {len(products_df)} products")
    
    print("Generating tracks...")
    tracks_df = generate_tracks(600)
    tracks_df.to_csv(os.path.join(DATA_DIR, "tracks.csv"), index=False)
    print(f"Generated {len(tracks_df)} tracks")
    
    print("Generating courses...")
    courses_df = generate_courses(200)
    courses_df.to_csv(os.path.join(DATA_DIR, "courses.csv"), index=False)
    print(f"Generated {len(courses_df)} courses")
    
    # Generate user interactions
    user_ids = list(range(1, 51))  # 50 users
    
    print("Generating movie ratings...")
    ratings_df = generate_interactions(movies_df, user_ids, 'movie_id')
    ratings_df.to_csv(os.path.join(DATA_DIR, "ratings.csv"), index=False)
    print(f"Generated {len(ratings_df)} ratings")
    
    print("Generating product reviews...")
    reviews_df = generate_interactions(products_df, user_ids, 'product_id')
    reviews_df.to_csv(os.path.join(DATA_DIR, "reviews.csv"), index=False)
    print(f"Generated {len(reviews_df)} reviews")
    
    print("Generating listening history...")
    listening_df = generate_interactions(tracks_df, user_ids, 'track_id')
    listening_df.to_csv(os.path.join(DATA_DIR, "listening_history.csv"), index=False)
    print(f"Generated {len(listening_df)} listening records")
    
    print("Generating enrollments...")
    enrollments_df = generate_interactions(courses_df, user_ids, 'course_id')
    enrollments_df.to_csv(os.path.join(DATA_DIR, "enrollments.csv"), index=False)
    print(f"Generated {len(enrollments_df)} enrollments")
    
    print("\n[SUCCESS] All data generated successfully!")
    print(f"Data files saved to: {DATA_DIR}")

if __name__ == "__main__":
    main()

