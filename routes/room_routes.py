from flask import Blueprint
from controllers.room_controller import create_room, get_room, get_admin_rooms, update_room_status, get_admin_stats

room_bp = Blueprint('room', __name__)

room_bp.route('/create', methods=['POST'])(create_room)
room_bp.route('/<room_key>', methods=['GET'])(get_room)
room_bp.route('/admin/<int:admin_id>', methods=['GET'])(get_admin_rooms)
room_bp.route('/<room_key>/status', methods=['PUT'])(update_room_status)
room_bp.route('/admin/<int:admin_id>/stats', methods=['GET'])(get_admin_stats)
