from pathlib import Path
from local_config import ADMIN_USERNAME, ADMIN_PASSWORD

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"

HOST = "127.0.0.1"
PORT = 8000

DB_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "",
    "database": "auto_gear_db"
}