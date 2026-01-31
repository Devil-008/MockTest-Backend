import MySQLdb
import os
from dotenv import load_dotenv

load_dotenv()

try:
    conn = MySQLdb.connect(
        host=os.getenv('MYSQL_HOST', 'localhost'),
        user=os.getenv('MYSQL_USER', 'root'),
        passwd=os.getenv('MYSQL_PASSWORD', '852456'),
        db='mocktest_db'
    )
    cursor = conn.cursor()
    
    cursor.execute("DESCRIBE users")
    columns = cursor.fetchall()
    print("Users Table Columns:")
    for col in columns:
        print(col)
        
    cursor.close()
    conn.close()

except Exception as e:
    print(f"Error: {e}")
