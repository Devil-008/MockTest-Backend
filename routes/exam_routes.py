from flask import Blueprint
from controllers.exam_controller import submit_exam, get_student_results, get_room_analtyics

exam_bp = Blueprint('exam', __name__)

exam_bp.route('/submit', methods=['POST'])(submit_exam)
exam_bp.route('/student/<int:student_id>', methods=['GET'])(get_student_results)
exam_bp.route('/analytics/<room_key>', methods=['GET'])(get_room_analtyics)
