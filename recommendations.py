from connection import get_pg_connection
import time

def get_recommendations(user_id, limit=5):
    start = time.perf_counter()

    conn = get_pg_connection()
    cur = conn.cursor()
    cur.execute("""
        WITH user_likes AS (
            SELECT movie_id
            FROM ratings
            WHERE user_id = %s AND rating >= 4
        ),
        candidate_scores AS (
            SELECT
                s.movie2 AS movie_id,
                SUM(s.similarity) AS score
            FROM movie_similarity s
            JOIN user_likes ul ON s.movie1 = ul.movie_id
            WHERE NOT EXISTS (
                SELECT 1 FROM ratings r
                WHERE r.user_id = %s AND r.movie_id = s.movie2
            )
            GROUP BY s.movie2
        )
        SELECT m.movie_id, m.title, m.genres, cs.score
        FROM candidate_scores cs
        JOIN movies m ON m.movie_id = cs.movie_id
        ORDER BY cs.score DESC
        LIMIT %s;
    """, (user_id, user_id, limit))

    results = cur.fetchall()
    conn.close()

    elapsed = time.perf_counter() - start
    print(f"[RECOMMENDATIONS] Computed in {elapsed:.4f}s")

    return results



def get_global_top_movies(user_id, limit):
    conn = get_pg_connection()
    cur = conn.cursor()

    # Select globally top-rated movies the user has not rated, requiring sufficient rating support
    cur.execute("""
        SELECT m.movie_id, m.title, m.genres, AVG(r.rating) AS avg_rating
        FROM movies m
        JOIN ratings r ON r.movie_id = m.movie_id
        WHERE NOT EXISTS (
            SELECT 1 FROM ratings ur
            WHERE ur.user_id = %s AND ur.movie_id = m.movie_id
        )
        GROUP BY m.movie_id
        HAVING COUNT(r.rating) >= 20
        ORDER BY avg_rating DESC
        LIMIT %s;
    """, (user_id, limit))

    rows = cur.fetchall()
    conn.close()

    # Match the same tuple format as similarity recommendations
    return [(row[0], row[1], row[2], row[3]) for row in rows]
