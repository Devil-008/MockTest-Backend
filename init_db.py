import MySQLdb
import os
from dotenv import load_dotenv

load_dotenv()

def init_db():
    try:
        conn = MySQLdb.connect(
            host=os.getenv('MYSQL_HOST', 'localhost'),
            user=os.getenv('MYSQL_USER', 'root'),
            passwd=os.getenv('MYSQL_PASSWORD', '852456')
        )
        cursor = conn.cursor()
        
        # Drop existing DB to clean slate (Safest approach for dev)
        cursor.execute("DROP DATABASE IF EXISTS mocktest_db")
        print("Dropped existing database.")
        
        cursor.execute("CREATE DATABASE mocktest_db")
        print("Created database 'mocktest_db'.")
        
        conn.select_db('mocktest_db')
        
        # Read schema.sql
        with open('schema.sql', 'r') as f:
            schema = f.read()
            
        # Execute schema - split by ';' because execute() usually takes one statement
        statements = schema.split(';')
        for stmt in statements:
            if stmt.strip():
                cursor.execute(stmt)
                
        print("Database schema initialized.")
        
        conn.commit()
        cursor.close()
        conn.close()

    except Exception as e:
        print(f"Error initializing DB: {e}")

if __name__ == '__main__':
    init_db()
