import psycopg2
import redis

# PostgreSQL connection
def get_pg_connection():
    with open("credentials.txt") as f:
        user, password = [line.strip() for line in f]

    conn = psycopg2.connect(
        host="s-l112.engr.uiowa.edu",
        port="5432",
        dbname=user,
        user=user,
        password=password
    )

    cur = conn.cursor()
    cur.execute("SET search_path TO project;")

    return conn

# Redis connection
def get_redis():
    r = redis.Redis(
        host="localhost",
        port=6379,
        db=0,
        decode_responses=True
    )
    r.ping()
    return r
