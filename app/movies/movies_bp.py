from flask import Blueprint, jsonify, request
from app import db

movies_bp = Blueprint('movies', __name__, url_prefix='/movies')

@movies_bp.route('/movies', methods=['GET'])
def get_movies():
    """Get a list of all movies."""
    with db.transaction() as cur:
        cur.execute("SELECT * FROM movies")
        movies = cur.fetchall()
    return jsonify(movies), 200

