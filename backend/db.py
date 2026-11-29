
import mysql.connector
from config import DB_CONFIG


def get_connection():
    settings = DB_CONFIG.copy()

    # Stop waiting too long if MySQL is unavailable.
    settings.setdefault("connection_timeout", 5)

    return mysql.connector.connect(**settings)