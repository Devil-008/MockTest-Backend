from flask import Blueprint
from controllers.contact_controller import send_contact_email

contact_bp = Blueprint('contact', __name__)

contact_bp.route('/send', methods=['POST'])(send_contact_email)
