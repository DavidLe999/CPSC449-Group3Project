from flask import Flask, jsonify, request
from flask import Blueprint
from app.movies import movies_bp
from app.showtimes import showtimes_bp
from app.orders import orders_bp

version = "v1"

def create_app():
    global version
    app = Flask(__name__)
    app.register_blueprint(movies_bp, url_prefix=f'/api/{version}/movies')
    app.register_blueprint(showtimes_bp, url_prefix=f'/api/{version}/showtimes')
    app.register_blueprint(orders_bp, url_prefix=f'/api/{version}/orders')
    return app