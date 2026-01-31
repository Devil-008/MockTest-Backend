from flask import request, jsonify
from extensions import mysql
import json
import datetime

def submit_exam():
    data = request.get_json()
    student_id = data.get('student_id')
    room_id = data.get('room_id')
    answers = data.get('answers') # List of {question_id, selected_option}
    time_taken = data.get('time_taken') # in seconds

    if not student_id or not room_id or answers is None:
        return jsonify({"message": "Missing required fields"}), 400

    cur = mysql.connection.cursor()
    
    # Get Room Marking Scheme
    cur.execute("SELECT * FROM rooms WHERE id = %s", (room_id,))
    room = cur.fetchone()
    if not room:
        cur.close()
        return jsonify({"message": "Room not found"}), 404

    marking_correct = room['marking_scheme_correct']
    marking_incorrect = room['marking_scheme_incorrect']

    # Get Correct Answers
    cur.execute("SELECT id, correct_ans FROM questions WHERE room_id = %s", (room_id,))
    questions_db = cur.fetchall()
    correct_answers_map = {q['id']: q['correct_ans'] for q in questions_db}

    # Calculate Score
    score = 0
    correct_count = 0
    incorrect_count = 0
    unattempted_count = 0
    detailed_report = []

    # Process answers
    # Convert input answers to a map for easier lookup
    student_answers_map = {int(a['question_id']): a['selected_option'] for a in answers}

    for q_id, correct_ans in correct_answers_map.items():
        selected_option = student_answers_map.get(q_id)
        
        is_correct = False
        outcome = "unattempted"
        
        if selected_option:
            if selected_option == correct_ans:
                score += marking_correct
                correct_count += 1
                is_correct = True
                outcome = "correct"
            else:
                score -= marking_incorrect
                incorrect_count += 1
                outcome = "incorrect"
        else:
             unattempted_count += 1

        detailed_report.append({
            "question_id": q_id,
            "selected_option": selected_option,
            "correct_option": correct_ans,
            "outcome": outcome
        })

    # Save Submission
    try:
        detailed_report_json = json.dumps(detailed_report)
        cur.execute("""
            INSERT INTO submissions (student_id, room_id, score, time_taken, detailed_report_json)
            VALUES (%s, %s, %s, %s, %s)
        """, (student_id, room_id, score, time_taken, detailed_report_json))
        submission_id = mysql.connection.insert_id()

        # Save individual answers (Optional, but good for detailed analytics later if JSON acts up)
        for item in detailed_report:
            cur.execute("""
                INSERT INTO answers (submission_id, question_id, selected_option, is_correct)
                VALUES (%s, %s, %s, %s)
            """, (submission_id, item['question_id'], item['selected_option'], item['outcome'] == 'correct'))

        mysql.connection.commit()
        cur.close()
        return jsonify({
            "message": "Exam submitted successfully",
            "score": score,
            "total_questions": len(questions_db),
            "correct": correct_count,
            "incorrect": incorrect_count,
            "unattempted": unattempted_count
        }), 201

    except Exception as e:
        mysql.connection.rollback()
        cur.close()
        return jsonify({"message": str(e)}), 500

def get_student_results(student_id):
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT s.*, r.room_key 
        FROM submissions s
        JOIN rooms r ON s.room_id = r.id
        WHERE s.student_id = %s
        ORDER BY s.submitted_at DESC
    """, (student_id,))
    results = cur.fetchall()
    
    # Parse detailed_report_json if needed, or send as is
    for r in results:
        if isinstance(r.get('detailed_report_json'), str):
            r['detailed_report'] = json.loads(r['detailed_report_json'])
        else:
             r['detailed_report'] = r['detailed_report_json']
        r.pop('detailed_report_json', None) # Clean up

    cur.close()
    return jsonify(results), 200

def get_room_analtyics(room_key):
    cur = mysql.connection.cursor()
    cur.execute("SELECT id FROM rooms WHERE room_key = %s", (room_key,))
    room = cur.fetchone()
    if not room:
        cur.close()
        return jsonify({"message": "Room not found"}), 404
    
    room_id = room['id']
    
    # Average score
    cur.execute("SELECT AVG(score) as avg_score, MIN(score) as min_score, MAX(score) as max_score, COUNT(*) as total_students FROM submissions WHERE room_id = %s", (room_id,))
    stats = cur.fetchone()
    
    # Top students
    cur.execute("""
        SELECT u.name, s.score, s.time_taken 
        FROM submissions s
        JOIN users u ON s.student_id = u.id
        WHERE s.room_id = %s
        ORDER BY s.score DESC
        LIMIT 10
    """, (room_id,))
    leaderboard = cur.fetchall()
    
    cur.close()
    return jsonify({
        "stats": stats,
        "leaderboard": leaderboard
    }), 200
