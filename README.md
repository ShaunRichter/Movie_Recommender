### Movie Recommendation System

---

### Overview
This project implements a movie recommendation system using the MovieLens dataset.
PostgreSQL is used as the primary database for persistent storage, while Redis is used for caching
and full-text search. The application supports user login, movie search, personalized
recommendations, and rating submission.

---

### Technologies Used
- Python 3.10+
- Flask
- PostgreSQL
- Redis Stack
- psycopg2
- redis-py

---

### Required Setup File

### credentials.txt (REQUIRED)
You must create a file named `credentials.txt` in the project root directory.

Format:
<postgres_username>
<postgres_password>

- Line 1: PostgreSQL username
- Line 2: PostgreSQL password

This file is required for database connection to postgres.

---

### Installation Instructions

1. Install Python dependencies:
pip install flask psycopg2-binary redis

2. Ensure PostgreSQL is running and accessible.
Add username and password to credentials.txt and then in connections.py update the host and port to be the correct ones for your database

3. Install and start Redis Stack.
If Redis is not running on localhost:6379, then update it in connection.py

---

### Setup

### Step 1: Load dataset in datasets directory into PostgreSQL
python populatePostgres.py

This will:
- Create the database schema
- Load users, movies, and ratings
- Create required indexes

---

### Step 2: Build movie similarity table
python buildSimilarityPostgres.py

This computes cosine similarity between movies for collaborative filtering.

---

### Step 3: Load movie metadata into Redis
python loadToRedis.py

This loads movie hashes into Redis and creates the full-text search index.

---

### Running the Application
python app.py

Open a browser and navigate to:
http://localhost:8888

---

### How to Use the Application

1. Login with a user ID.
2. If the user does not have a name, enter a name to register.
3. Search for movies using the search box.
4. View personalized movie recommendations.
5. Rate movies directly from the recommendations list.
6. Ratings are stored in PostgreSQL and cached values are updated in Redis.

---

### Design Notes
- PostgreSQL is the main persisetent database for users, movies, and ratings.
- Redis is used for caching user-rated movies and supporting fast full-text search.
- Cached data uses expiration to balance performance and freshness.
- All database connections are properly closed.

---

