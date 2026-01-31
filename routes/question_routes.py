from flask import Blueprint
from controllers.question_controller import add_questions, get_questions, upload_questions

question_bp = Blueprint('question', __name__)

question_bp.route('/add', methods=['POST'])(add_questions)
question_bp.route('/upload', methods=['POST'])(upload_questions)
question_bp.route('/<room_key>', methods=['GET'])(get_questions)
