import mysql.connector
from mysql.connector import pooling
from .config import Config


connection_pool = pooling.MySQLConnectionPool(
    pool_name=Config.MYSQL_POOL_NAME,
    pool_size=Config.MYSQL_POOL_SIZE,
    host=Config.MYSQL_HOST,
    port=Config.MYSQL_PORT,
    user=Config.MYSQL_USER,
    password=Config.MYSQL_PASSWORD,
    database=Config.MYSQL_DB,
    charset='utf8mb4',
    collation='utf8mb4_0900_ai_ci'
)


def get_conn():
    return connection_pool.get_connection()






