import psycopg2
import csv
from psycopg2.extras import execute_batch
from connection import get_pg_connection

# Create Schema
def create_schema(conn):
    print("Ensuring schema and tables exist...")

    with conn.cursor() as cur:
        # Schema
        cur.execute("CREATE SCHEMA IF NOT EXISTS project;")
        cur.execute("SET search_path TO project;")

        # Users table
        cur.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INT PRIMARY KEY,
            name TEXT,
            last_name TEXT,
            age INT,
            favorite_genre TEXT,
            favorite_movie TEXT
        );
        """)

        # Movies table
        cur.execute("""
        CREATE TABLE IF NOT EXISTS movies (
            movie_id INT PRIMARY KEY,
            title TEXT NOT NULL,
            genres TEXT
        );
        """)

        # Ratings table
        cur.execute("""
        CREATE TABLE IF NOT EXISTS ratings (
            user_id INT NOT NULL,
            movie_id INT NOT NULL,
            rating FLOAT NOT NULL,
            PRIMARY KEY (user_id, movie_id),
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (movie_id) REFERENCES movies(movie_id)
        );
        """)

        # Indexes used for quick queries
        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_ratings_user ON ratings(user_id);"
        )
        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_ratings_movie ON ratings(movie_id);"
        )
        cur.execute(
            "CREATE INDEX IF NOT EXISTS idx_ratings_rating ON ratings(rating);"
        )

    conn.commit()
    print("Schema ready")


# Load users using ratings file
def load_users(conn):
    print("Loading users")

    # Create sql insert statement
    insert_sql = """
    INSERT INTO users (user_id)
    VALUES (%s)
    ON CONFLICT (user_id) DO NOTHING
    """

    user_ids = set()

    # Read ratings file get unique user IDs
    with open("datasets/ratings.csv", encoding="latin-1") as f:
        reader = csv.DictReader(f)
        for row in reader:
            user_ids.add(int(row["userId"]))

    data = [(uid,) for uid in user_ids]

    with conn.cursor() as cur:
        execute_batch(cur, insert_sql, data, page_size=5000)

    conn.commit()
    print(f"Loaded {len(data)} users")


# Load movies into database
def load_movies(conn):
    print("Loading movies")

    # Create sql insert statement
    insert_sql = """
    INSERT INTO movies (movie_id, title, genres)
    VALUES (%s, %s, %s)
    ON CONFLICT (movie_id) DO NOTHING
    """

    data = []

    # Read movies file get parameters to pass to sql statement
    with open("datasets/movies.csv", encoding="latin-1") as f:
        reader = csv.reader(f)
        next(reader)

        for row in reader:
            movie_id = int(row[0])

            genres = ""
            for col in reversed(row[1:]):
                if col.strip():
                    genres = col.strip()
                    break

            title_parts = []
            for col in row[1:]:
                if col.strip() == genres:
                    break
                title_parts.append(col)

            title = ",".join(title_parts).strip().strip('"')
            data.append((movie_id, title, genres))

    with conn.cursor() as cur:
        execute_batch(cur, insert_sql, data, page_size=1000)

    conn.commit()
    print(f"Loaded {len(data)} movies")


# Load ratings into database
def load_ratings(conn):
    print("Loading ratings")

    # Create sql insert statement
    insert_sql = """
    INSERT INTO ratings (user_id, movie_id, rating)
    VALUES (%s, %s, %s)
    ON CONFLICT (user_id, movie_id)
    DO UPDATE SET rating = EXCLUDED.rating
    """

    data = []

    # Read ratings file get parameters to pass to sql statement
    with open("datasets/ratings.csv", encoding="latin-1") as f:
        reader = csv.DictReader(f)
        for row in reader:
            data.append((
                int(row["userId"]),
                int(row["movieId"]),
                float(row["rating"])
            ))

    with conn.cursor() as cur:
        execute_batch(cur, insert_sql, data, page_size=5000)

    conn.commit()
    print(f"Loaded {len(data)} ratings")


if __name__ == "__main__":
    conn = get_pg_connection()

    create_schema(conn)
    load_users(conn)
    load_movies(conn)
    load_ratings(conn)

    conn.close()
    print("PostgreSQL import complete")
