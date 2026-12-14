import time
from connection import get_pg_connection


def build_movie_similarity():
    conn = get_pg_connection()
    cur = conn.cursor()

    print("Rebuilding movie similarity (cosine collaborative filtering)...")
    start = time.time()

    # Ensure similarity table exists
    cur.execute("""
    CREATE TABLE IF NOT EXISTS movie_similarity (
        movie1 INT,
        movie2 INT,
        similarity FLOAT,
        PRIMARY KEY (movie1, movie2)
    );
    """)

    # Clear old similarities
    cur.execute("TRUNCATE movie_similarity;")

    # Build cosine similarity
    cur.execute("""
    WITH user_top_movies AS (
        -- Top-rated movies per user (implicit likes)
        SELECT user_id, movie_id
        FROM (
            SELECT
                user_id,
                movie_id,
                ROW_NUMBER() OVER (
                    PARTITION BY user_id
                    ORDER BY rating DESC
                ) AS rn
            FROM ratings
            WHERE rating >= 4
        ) t
        WHERE rn <= 30
    ),

    movie_user_counts AS (
        -- Number of users who liked each movie
        SELECT
            movie_id,
            COUNT(DISTINCT user_id) AS user_count
        FROM user_top_movies
        GROUP BY movie_id
    ),

    movie_pairs AS (
        -- Number of shared users between movie pairs
        SELECT
            a.movie_id AS movie1,
            b.movie_id AS movie2,
            COUNT(DISTINCT a.user_id) AS shared_users
        FROM user_top_movies a
        JOIN user_top_movies b
          ON a.user_id = b.user_id
         AND a.movie_id < b.movie_id
        GROUP BY a.movie_id, b.movie_id
        HAVING COUNT(DISTINCT a.user_id) >= 3
    )

    INSERT INTO movie_similarity (movie1, movie2, similarity)
    SELECT
        p.movie1,
        p.movie2,
        p.shared_users::FLOAT / SQRT(m1.user_count * m2.user_count)
    FROM movie_pairs p
    JOIN movie_user_counts m1 ON p.movie1 = m1.movie_id
    JOIN movie_user_counts m2 ON p.movie2 = m2.movie_id;
    """)

    # Indexes for fast recommendation queries
    cur.execute("""
    CREATE INDEX IF NOT EXISTS idx_sim_movie1
    ON movie_similarity(movie1);
    """)

    cur.execute("""
    CREATE INDEX IF NOT EXISTS idx_sim_movie2
    ON movie_similarity(movie2);
    """)

    cur.execute("""
    CREATE INDEX IF NOT EXISTS idx_sim_score
    ON movie_similarity(similarity DESC);
    """)

    conn.commit()
    conn.close()

    elapsed = time.time() - start
    print(f"Similarity build complete in {elapsed:.1f} seconds")


if __name__ == "__main__":
    build_movie_similarity()
