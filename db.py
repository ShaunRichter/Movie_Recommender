from connection import get_pg_connection

# Check if user exists
def user_exists(user_id):
    conn = get_pg_connection()
    cur = conn.cursor()

    cur.execute(
        """
        SELECT name
        FROM users
        WHERE user_id = %s
          AND name IS NOT NULL;
        """,
        (user_id,)
    )

    row = cur.fetchone()
    conn.close()
    return row

# Create new user with only user_id and name
def create_user(user_id, name):
    conn = get_pg_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE users SET name = %s WHERE user_id = %s;",
        (name, user_id)
    )
    conn.commit()
    conn.close()

# Update rating of a movie by a user
def upsert_rating(user_id, movie_id, rating):
    conn = get_pg_connection()
    cur = conn.cursor()

    cur.execute("""
        INSERT INTO ratings (user_id, movie_id, rating)
        VALUES (%s, %s, %s)
        ON CONFLICT (user_id, movie_id)
        DO UPDATE SET rating = EXCLUDED.rating;
    """, (user_id, movie_id, rating))

    conn.commit()
    conn.close()

# Get the entire user profile details
def get_user_profile(user_id):
    conn = get_pg_connection()
    cur = conn.cursor()

    cur.execute("""
        SELECT name, last_name, age, favorite_genre, favorite_movie
        FROM users
        WHERE user_id = %s;
    """, (user_id,))

    row = cur.fetchone()
    conn.close()

    if not row:
        return None

    return {
        "name": row[0],
        "last_name": row[1],
        "age": row[2],
        "favorite_genre": row[3],
        "favorite_movie": row[4]
    }

# Update user profile details
def update_user_profile(user_id, last_name, age, favorite_genre, favorite_movie):
    conn = get_pg_connection()
    cur = conn.cursor()

    cur.execute("""
        UPDATE users
        SET last_name = %s,
            age = %s,
            favorite_genre = %s,
            favorite_movie = %s
        WHERE user_id = %s;
    """, (last_name, age, favorite_genre, favorite_movie, user_id))

    conn.commit()
    conn.close()
