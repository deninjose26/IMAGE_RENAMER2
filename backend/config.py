import os


class Config:
    MYSQL_HOST = os.getenv('localhost', '127.0.0.1')
    MYSQL_PORT = int(os.getenv('MYSQL_PORT', '3306'))
    MYSQL_USER = os.getenv('root', 'root')
    MYSQL_PASSWORD = os.getenv('password123', 'password123')
    MYSQL_DB = os.getenv('record_renamer', 'record_renamer')
    MYSQL_POOL_NAME = os.getenv('MYSQL_POOL_NAME', 'rr_pool')
    MYSQL_POOL_SIZE = int(os.getenv('MYSQL_POOL_SIZE', '5'))






