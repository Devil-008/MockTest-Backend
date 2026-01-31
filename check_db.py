import MySQLdb
import os
from dotenv import load_dotenv

load_dotenv()

try:
    # Connect without DB first to check/create DB
    conn = MySQLdb.connect(
        host=os.getenv('MYSQL_HOST', 'localhost'),
        user=os.getenv('MYSQL_USER', 'root'),
        passwd=os.getenv('MYSQL_PASSWORD', '852456')
    )
    cursor = conn.cursor()
    
    cursor.execute("SHOW DATABASES LIKE 'mocktest_db'")
    result = cursor.fetchone()
    
    if result:
        print("Database 'mocktest_db' exists.")
        conn.select_db('mocktest_db')
        cursor.execute("SHOW TABLES")
        tables = cursor.fetchall()
        print("Tables:", [t[0] for t in tables])
    else:
        print("Database 'mocktest_db' does NOT exist.")
        
    cursor.close()
    conn.close()

except Exception as e:
    print(f"Error: {e}")
