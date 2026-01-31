import MySQLdb
import os
from dotenv import load_dotenv
import bcrypt
import json

load_dotenv()

def seed_database():
    try:
        conn = MySQLdb.connect(
            host=os.getenv('MYSQL_HOST', 'localhost'),
            user=os.getenv('MYSQL_USER', 'root'),
            passwd=os.getenv('MYSQL_PASSWORD', '852456'),
            db=os.getenv('MYSQL_DB', 'mocktest_db')
        )
        cur = conn.cursor()
        
        # 1. Create Users
        password_hash = bcrypt.hashpw(b'password', bcrypt.gensalt()).decode('utf-8')
        
        # Check if admin exists to avoid duplicates if re-run without drop
        cur.execute("SELECT id FROM users WHERE email = 'admin@test.com'")
        if not cur.fetchone():
            cur.execute("INSERT INTO users (name, email, password_hash, role) VALUES (%s, %s, %s, %s)",
                        ("Admin User", "admin@test.com", password_hash, "admin"))
            admin_id = conn.insert_id()
            print(f"Created Admin: admin@test.com (ID: {admin_id})")
        else:
            print("Admin already exists.")
            cur.execute("SELECT id FROM users WHERE email = 'admin@test.com'")
            admin_id = cur.fetchone()[0]

        # Students
        for i in range(1, 5):
            email = f"student{i}@test.com"
            cur.execute("SELECT id FROM users WHERE email = %s", (email,))
            if not cur.fetchone():
                cur.execute("INSERT INTO users (name, email, password_hash, role) VALUES (%s, %s, %s, %s)",
                            (f"Student {i}", email, password_hash, "student"))
                print(f"Created Student: {email}")
            else:
                print(f"Student {email} already exists.")

        # 2. Create Room
        room_key = "DEMO01"
        cur.execute("SELECT id FROM rooms WHERE room_key = %s", (room_key,))
        existing_room = cur.fetchone()
        
        if not existing_room:
            cur.execute("""
                INSERT INTO rooms (room_key, admin_id, test_duration, marking_scheme_correct, marking_scheme_incorrect)
                VALUES (%s, %s, %s, %s, %s)
            """, (room_key, admin_id, 30, 4.0, 1.0))
            room_id = conn.insert_id()
            print(f"Created Room: {room_key} (ID: {room_id})")
            
            # 3. Add Questions only if room is new
            questions = [
                {
                    "topic": "Math",
                    "question_text": "What is 2 + 2?",
                    "options": ["3", "4", "5", "6"],
                    "correct_ans": "4",
                    "image_url": None
                },
                {
                    "topic": "GK",
                    "question_text": "What is the capital of France?",
                    "options": ["London", "Berlin", "Paris", "Madrid"],
                    "correct_ans": "Paris",
                    "image_url": None
                },
                {
                    "topic": "Science",
                    "question_text": "Which planet is known as the Red Planet?",
                    "options": ["Earth", "Mars", "Jupiter", "Venus"],
                    "correct_ans": "Mars",
                    "image_url": None
                },
                {
                    "topic": "Math",
                    "question_text": "What is 10 * 10?",
                    "options": ["100", "1000", "50", "20"],
                    "correct_ans": "100",
                    "image_url": None
                },
                {
                    "topic": "History",
                    "question_text": "Who wrote 'Hamlet'?",
                    "options": ["Charles Dickens", "J.K. Rowling", "William Shakespeare", "Mark Twain"],
                    "correct_ans": "William Shakespeare",
                    "image_url": None
                }
            ]

            for q in questions:
                cur.execute("""
                    INSERT INTO questions (room_id, topic, question_text, options_json, correct_ans, image_url)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (room_id, q['topic'], q['question_text'], json.dumps(q['options']), q['correct_ans'], q['image_url']))
            
            print("Created 5 Questions")
        else:
            print(f"Room {room_key} already exists.")

        conn.commit()
        cur.close()
        conn.close()
        print("Database seeded successfully!")

    except Exception as e:
        print(f"Error seeding DB: {e}")

if __name__ == '__main__':
    seed_database()
