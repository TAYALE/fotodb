import os
from contextlib import contextmanager

import mysql.connector
from mysql.connector import pooling
from dotenv import load_dotenv

load_dotenv()

_pool = None


def _get_config() -> dict:
    return {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "3306")),
        "database": os.getenv("DB_NAME", "fotodb"),
        "user": os.getenv("DB_USER", "fotodb"),
        "password": os.getenv("DB_PASSWORD", "fotodbpassword"),
        "charset": "utf8mb4",
        "collation": "utf8mb4_unicode_ci",
    }


def get_pool(pool_size: int = 5) -> pooling.MySQLConnectionPool:
    global _pool
    if _pool is None:
        _pool = pooling.MySQLConnectionPool(
            pool_name="fotodb_pool",
            pool_size=pool_size,
            **_get_config(),
        )
    return _pool


@contextmanager
def get_connection():
    pool = get_pool()
    conn = pool.get_connection()
    try:
        yield conn
    finally:
        try:
            conn.close()
        except Exception:
            pass
