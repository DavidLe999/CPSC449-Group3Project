from flask import Blueprint, jsonify, request

from tests.conftest import db

orders_bp = Blueprint('orders', __name__, url_prefix='/orders')

@orders_bp.route('/orders', methods=['POST'])
def create_order():
    """Create a new order."""
    data = request.get_json()
    user_id = data.get('user_id')
    movie_id = data.get('movie_id')
    quantity = data.get('quantity')

    if not user_id or not movie_id or not quantity:
        return jsonify({'error': 'Missing required fields'}), 400

    # Check if there is already a conflict for what the seat says (From GET) and when the user is trying to reserve it (From POST)
    with db.transaction() as cur:
        cur.execute(
            "SELECT * FROM orders WHERE user_id = %s AND movie_id = %s AND status = 'active'",
            (user_id, movie_id)
        )
        existing_order = cur.fetchone()

        if existing_order:
            return jsonify({'error': 'User already has an active order for this movie'}), 409

    with db.transaction() as cur:
        cur.execute(
            "INSERT INTO orders (user_id, movie_id, quantity) VALUES (%s, %s, %s)",
            (user_id, movie_id, quantity)
        )
        order_id = cur.lastrowid

    return jsonify({'order_id': order_id}), 201

@orders_bp.route('/orders/<int:order_id>', methods=['PUT'])
def cancel_order(order_id):
    """Cancel an existing order."""
    with db.transaction() as cur:
        cur.execute("SELECT * FROM orders WHERE id = %s", (order_id,))
        order = cur.fetchone()

        if not order:
            return jsonify({'error': 'Order not found'}), 404

        if order['status'] == 'cancelled':
            return jsonify({'error': 'Order is already cancelled'}), 400

        cur.execute(
            "UPDATE orders SET status = 'cancelled' WHERE id = %s",
            (order_id,)
        )

    return jsonify({'message': 'Order cancelled successfully'}), 200