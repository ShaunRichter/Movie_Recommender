from connection import get_pg_connection, get_redis
import json
import time

r = get_redis()

def get_user_rated_movies(user_id, ttl=300):
    cache_key = f"user:ratings:{user_id}"

    # Return cached ratings if available
    cached = r.get(cache_key)
    if cached:
        return json.loads(cached)

    # Query PostgreSQL for the user's rated movies
    conn = get_pg_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT m.movie_id, m.title, m.genres, r.rating
        FROM ratings r
        JOIN movies m ON m.movie_id = r.movie_id
        WHERE r.user_id = %s
        ORDER BY r.rating DESC;
    """, (user_id,))

    rows = cur.fetchall()
    conn.close()

    # Format results for caching and UI use
    result = [
        {
            "movie_id": row[0],
            "title": row[1],
            "genres": row[2],
            "rating": float(row[3])
        }
        for row in rows
    ]

    # Cache the user's rated movies with expiration
    r.set(cache_key, json.dumps(result), ex=ttl)
    return result


# Remove cached ratings when the user submits a new rating
def invalidate_user_cache(user_id):
    r.delete(f"user:ratings:{user_id}")


def search_movies_for_user(user_id, search_term, limit=10):
    # Ensure user ratings are cached for fast lookup
    user_ratings_key = f"user:ratings:{user_id}"

    cached = r.get(user_ratings_key)
    if not cached:
        get_user_rated_movies(user_id)
        cached = r.get(user_ratings_key)

    # Build a lookup of movies the user has already rated
    user_ratings = {
        m["movie_id"]: m["rating"]
        for m in json.loads(cached)
    }

    # Redis full-text search
    results = r.execute_command(
        "FT.SEARCH",
        "movies_index",
        f"@title:{search_term}*",
        "LIMIT", 0, limit
    )


    movies = []

    # Parse Redis search results and annotate with user context
    for i in range(1, len(results), 2):
        key = results[i]
        fields = results[i + 1]

        field_dict = dict(zip(fields[::2], fields[1::2]))
        movie_id = int(key.split(":")[1])

        movies.append({
            "movie_id": movie_id,
            "title": field_dict.get("title"),
            "genres": field_dict.get("genres"),
            "avg_rating": float(field_dict.get("avg_rating", 0)),
            "seen": movie_id in user_ratings,
            "user_rating": user_ratings.get(movie_id)
        })

    return movies


# Recompute average rating in PostgreSQL after a new rating
def update_movie_avg_rating(movie_id):
    conn = get_pg_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT COALESCE(ROUND(AVG(rating)::numeric, 4), 0)
        FROM ratings
        WHERE movie_id = %s;
    """, (movie_id,))

    avg_rating = float(cur.fetchone()[0])
    conn.close()

    r.hset(f"movie:{movie_id}", "avg_rating", avg_rating)



