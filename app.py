from flask import Flask, request, render_template, redirect, url_for
import db
from recommendations import get_recommendations
from userCache import get_user_rated_movies, search_movies_for_user, invalidate_user_cache, update_movie_avg_rating
import subprocess
from userCache import r as redis_client

app = Flask(__name__)

# Login Page
@app.route("/", methods=["GET"])
def login():
    return render_template("login.html")

# Handle Login
@app.route("/login", methods=["POST"])
def handle_login():
    user_id = int(request.form["user_id"])
    user = db.user_exists(user_id)

    if user:
        return redirect(url_for("home", user_id=user_id))
    else:
        return redirect(url_for("register", user_id=user_id))

# Register Page
@app.route("/register", methods=["GET", "POST"])
def register():
    user_id = request.args.get("user_id")

    if request.method == "POST":
        name = request.form["name"]
        db.create_user(user_id, name)
        return redirect(url_for("home", user_id=user_id))

    return render_template("register.html", user_id=user_id)

# Home Page
@app.route("/home")
def home():
    user_id = int(request.args.get("user_id"))

    # User name
    name = db.user_exists(user_id)[0]

    # Cached rated movies
    rated_movies = get_user_rated_movies(user_id)

    # Top 5 recommendations
    recommendations = get_recommendations(user_id)

    return render_template(
        "home.html",
        name=name,
        user_id=user_id,
        rated_movies=rated_movies,
        recommendations=recommendations
    )

# Search
@app.route("/search")
def search():
    user_id = int(request.args.get("user_id"))
    term = request.args.get("q")

    results = search_movies_for_user(user_id, term)

    return render_template(
        "home.html",
        name=db.user_exists(user_id)[0],
        user_id=user_id,
        rated_movies=get_user_rated_movies(user_id),
        recommendations=get_recommendations(user_id),
        search_results=results
    )

@app.route("/rate", methods=["POST"])
def rate_movie():
    user_id = int(request.form["user_id"])
    movie_id = int(request.form["movie_id"])
    rating = float(request.form["rating"])

    # Store rating in Postgres
    db.upsert_rating(user_id, movie_id, rating)

    # Invalidate cached user ratings
    invalidate_user_cache(user_id)

    # Update movie avg rating in Redis
    update_movie_avg_rating(movie_id)

    # Rebuild similarity asynchronously
    # subprocess.Popen(
    #     ["python", "buildSimilarityPostgres.py"],
    #     stdout=subprocess.DEVNULL,
    #     stderr=subprocess.DEVNULL
    # )

    return redirect(url_for("home", user_id=user_id))

@app.route("/profile", methods=["GET", "POST"])
def profile():
    user_id = int(request.args.get("user_id"))

    if request.method == "POST":
        last_name = request.form["last_name"]
        age = request.form["age"] or None
        favorite_genre = request.form["favorite_genre"]
        favorite_movie = request.form["favorite_movie"]

        db.update_user_profile(
            user_id,
            last_name,
            age,
            favorite_genre,
            favorite_movie
        )

        return redirect(url_for("home", user_id=user_id))

    profile = db.get_user_profile(user_id)

    return render_template(
        "profile.html",
        user_id=user_id,
        profile=profile
    )

@app.teardown_appcontext
def close_resources(exception=None):
    try:
        redis_client.close()
    except Exception:
        pass


if __name__ == "__main__":
    app.run(port=8888, debug=True)
