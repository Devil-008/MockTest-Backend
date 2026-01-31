from flask import Flask, jsonify
from flask_cors import CORS
from dotenv import load_dotenv
import os
from extensions import mysql
from config import Config
from routes.auth_routes import auth_bp

from routes.room_routes import room_bp
from routes.question_routes import question_bp
from routes.exam_routes import exam_bp
from routes.contact_routes import contact_bp

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.config.from_object(Config)

CORS(app)
mysql.init_app(app)

# Register Blueprints
app.register_blueprint(auth_bp, url_prefix='/api/auth')
app.register_blueprint(room_bp, url_prefix='/api/rooms')
app.register_blueprint(question_bp, url_prefix='/api/questions')
app.register_blueprint(exam_bp, url_prefix='/api/exam')
app.register_blueprint(contact_bp, url_prefix='/api/contact')

@app.route('/')
def home():
    return jsonify({"message": "Mock Test API is running!"})

if __name__ == '__main__':
    app.run(debug=True, port=5000)
