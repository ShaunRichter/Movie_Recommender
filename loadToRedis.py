from connection import get_pg_connection, get_redis
import redis

def load_movies_to_redis():
    # Connect to PostgreSQL and Redis
    pg = get_pg_connection()
    r = get_redis()


    # Retrieve movies and compute average ratings
    cur = pg.cursor()
    cur.execute("""
        SELECT m.movie_id, m.title, m.genres,
               COALESCE(ROUND(AVG(r.rating)::numeric, 4), 0)
        FROM movies m
        LEFT JOIN ratings r ON r.movie_id = m.movie_id
        GROUP BY m.movie_id, m.title, m.genres;
    """)

    rows = cur.fetchall()

    # Insert movie hashes into Redis
    pipe = r.pipeline(transaction=False)
    for movie_id, title, genres, avg_rating in rows:
        pipe.hset(f"movie:{movie_id}", mapping={
            "title": title,
            "genres": genres or "",
            "avg_rating": float(avg_rating)
        })
    pipe.execute()

    # Create Redis full-text search index if it does not exist
    try:
        r.execute_command("FT.INFO", "movies_index")
    except redis.exceptions.ResponseError:
        r.execute_command(
            "FT.CREATE", "movies_index",
            "ON", "HASH",
            "PREFIX", "1", "movie:",
            "SCHEMA",
            "title", "TEXT",
            "genres", "TAG",
            "avg_rating", "NUMERIC"
        )

    pg.close()
    r.close()

if __name__ == "__main__":
    load_movies_to_redis()
