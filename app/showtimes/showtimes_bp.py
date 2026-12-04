from flask import Blueprint, jsonify, request

from app import db

showtimes_bp = Blueprint('showtimes', __name__, url_prefix='/showtimes')

@showtimes_bp.route('/showtimes', methods=['GET'])
def get_showtimes():
    """Get a list of all showtimes."""
    with db.transaction() as cur:
        cur.execute("SELECT * FROM showtimes")
        showtimes = cur.fetchall()
    return jsonify(showtimes), 200

@showtimes_bp.route('/showtimes/<int:showtime_id>', methods=['GET'])
def get_showtime(showtime_id):
    """Get a specific showtime by ID."""
    with db.transaction() as cur:
        cur.execute("SELECT * FROM showtimes WHERE id = %s", (showtime_id,))
        showtime = cur.fetchone()
    if not showtime:
        return jsonify({'error': 'Showtime not found'}), 404
    return jsonify(showtime), 200

@showtimes_bp.route('/showtimes/<int:showtime_id>/holds', methods=['POST'])
def reserve_seat(showtime_id):
    """Reserve a seat for a specific showtime."""
    data = request.get_json()
    seat_number = data.get('seat_number')

    if not showtime_id or not seat_number:
        return jsonify({'error': 'Missing required fields'}), 400

    with db.transaction() as cur:
        # Check if the seat is already reserved
        cur.execute(
            "SELECT * FROM reservations WHERE showtime_id = %s AND seat_number = %s",
            (showtime_id, seat_number)
        )
        existing_reservation = cur.fetchone()

        if existing_reservation:
            return jsonify({'error': 'Seat already reserved'}), 400

        # Reserve the seat
        cur.execute(
            "INSERT INTO reservations (showtime_id, seat_number) VALUES (%s, %s)",
            (showtime_id, seat_number)
        )
        reservation_id = cur.lastrowid

    return jsonify({'reservation_id': reservation_id}), 201