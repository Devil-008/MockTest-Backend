from flask import request, jsonify
from extensions import mysql
import random
import string
from flask import current_app

def generate_room_key():
    return ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))

def create_room():
    data = request.get_json()
    admin_id = data.get('admin_id')
    test_duration = data.get('test_duration') # in minutes
    marking_correct = data.get('marking_scheme_correct', 1.0)
    marking_incorrect = data.get('marking_scheme_incorrect', 0.0)

    if not admin_id or not test_duration:
        return jsonify({"message": "Missing required fields"}), 400

    room_key = generate_room_key()
    
    cur = mysql.connection.cursor()
    try:
        # Ensure unique room key (simple retry logic could be added here)
        cur.execute("SELECT id FROM rooms WHERE room_key = %s", (room_key,))
        if cur.fetchone():
             room_key = generate_room_key() # Try once more

        cur.execute("""
            INSERT INTO rooms (room_key, admin_id, test_duration, marking_scheme_correct, marking_scheme_incorrect)
            VALUES (%s, %s, %s, %s, %s)
        """, (room_key, admin_id, test_duration, marking_correct, marking_incorrect))
        mysql.connection.commit()
        cur.close()
        return jsonify({"message": "Room created successfully", "room_key": room_key}), 201
    except Exception as e:
        mysql.connection.rollback()
        cur.close()
        return jsonify({"message": str(e)}), 500

def get_room(room_key):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM rooms WHERE room_key = %s", (room_key,))
    room = cur.fetchone()
    cur.close()

    if not room:
        return jsonify({"message": "Room not found"}), 404
    
    return jsonify(room), 200

def get_admin_rooms(admin_id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM rooms WHERE admin_id = %s ORDER BY created_at DESC", (admin_id,))
    rooms = cur.fetchall()
    cur.close()
    return jsonify(rooms), 200

def update_room_status(room_key):
    data = request.get_json()
    status = data.get('status')
    
    if status not in ['active', 'closed', 'locked']:
        return jsonify({"message": "Invalid status"}), 400

    cur = mysql.connection.cursor()
    try:
        cur.execute("UPDATE rooms SET status = %s WHERE room_key = %s", (status, room_key))
        mysql.connection.commit()
        cur.close()
        return jsonify({"message": "Room status updated"}), 200
    except Exception as e:
        mysql.connection.rollback()
        cur.close()
        return jsonify({"message": str(e)}), 500

def get_admin_stats(admin_id):
    cur = mysql.connection.cursor()
    
    # Get rooms for this admin
    cur.execute("SELECT id, room_key, status, test_duration, created_at FROM rooms WHERE admin_id = %s", (admin_id,))
    rooms = cur.fetchall()
    room_ids = [r['id'] for r in rooms]
    
    # Total questions across all rooms
    total_questions = 0
    if room_ids:
        format_strings = ','.join(['%s'] * len(room_ids))
        cur.execute(f"SELECT COUNT(*) as cnt FROM questions WHERE room_id IN ({format_strings})", tuple(room_ids))
        result = cur.fetchone()
        total_questions = result['cnt'] if result else 0
    
    # Total submissions across all rooms
    total_submissions = 0
    submissions_data = []
    if room_ids:
        format_strings = ','.join(['%s'] * len(room_ids))
        cur.execute(f"SELECT COUNT(*) as cnt FROM submissions WHERE room_id IN ({format_strings})", tuple(room_ids))
        result = cur.fetchone()
        total_submissions = result['cnt'] if result else 0
        
        # Get submissions with details for charts
        cur.execute(f"""
            SELECT s.id, s.score, s.time_taken, s.submitted_at, s.room_id, r.room_key, u.name as student_name
            FROM submissions s
            JOIN rooms r ON s.room_id = r.id
            JOIN users u ON s.student_id = u.id
            WHERE s.room_id IN ({format_strings})
            ORDER BY s.submitted_at DESC
            LIMIT 50
        """, tuple(room_ids))
        submissions_data = cur.fetchall()
    
    # Unique students who attempted exams
    unique_students = 0
    if room_ids:
        format_strings = ','.join(['%s'] * len(room_ids))
        cur.execute(f"SELECT COUNT(DISTINCT student_id) as cnt FROM submissions WHERE room_id IN ({format_strings})", tuple(room_ids))
        result = cur.fetchone()
        unique_students = result['cnt'] if result else 0
    
    # Total users in system (for context)
    cur.execute("SELECT COUNT(*) as cnt FROM users WHERE role = 'student'")
    result = cur.fetchone()
    total_students_system = result['cnt'] if result else 0
    
    cur.execute("SELECT COUNT(*) as cnt FROM users WHERE role = 'admin'")
    result = cur.fetchone()
    total_admins = result['cnt'] if result else 0
    
    # Stats per room
    room_stats = []
    for room in rooms:
        cur.execute("""
            SELECT COUNT(*) as submissions, AVG(score) as avg_score, MAX(score) as max_score, MIN(score) as min_score
            FROM submissions WHERE room_id = %s
        """, (room['id'],))
        rs = cur.fetchone()
        cur.execute("SELECT COUNT(*) as cnt FROM questions WHERE room_id = %s", (room['id'],))
        qc = cur.fetchone()
        room_stats.append({
            'room_key': room['room_key'],
            'status': room['status'],
            'test_duration': room['test_duration'],
            'created_at': room['created_at'].isoformat() if room['created_at'] else None,
            'questions': qc['cnt'] if qc else 0,
            'submissions': rs['submissions'] if rs else 0,
            'avg_score': float(rs['avg_score']) if rs and rs['avg_score'] else 0,
            'max_score': float(rs['max_score']) if rs and rs['max_score'] else 0,
            'min_score': float(rs['min_score']) if rs and rs['min_score'] else 0,
        })
    
    cur.close()
    
    return jsonify({
        'total_rooms': len(rooms),
        'active_rooms': len([r for r in rooms if r['status'] == 'active']),
        'closed_rooms': len([r for r in rooms if r['status'] == 'closed']),
        'total_questions': total_questions,
        'total_submissions': total_submissions,
        'unique_students': unique_students,
        'total_students_system': total_students_system,
        'total_admins': total_admins,
        'room_stats': room_stats,
        'recent_submissions': submissions_data
    }), 200
