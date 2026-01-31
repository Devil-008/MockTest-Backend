import os

class Config:
    MYSQL_HOST = os.getenv('MYSQL_HOST', 'localhost')
    MYSQL_USER = os.getenv('MYSQL_USER', 'root')
    MYSQL_PASSWORD = os.getenv('MYSQL_PASSWORD', '852456')
    MYSQL_DB = os.getenv('MYSQL_DB', 'mocktest_db')
    SECRET_KEY = os.getenv('SECRET_KEY', 'default_secret_key')
    MYSQL_CURSORCLASS = 'DictCursor'
