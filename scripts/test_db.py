import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.services.database_service import get_db_connection


try:
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT version(), current_database()")
            version, database = cur.fetchone()

            print("Database connection successful")
            print("Database:", database)
            print("PostgreSQL:", version.split(",")[0])

except Exception as e:
    print("Database connection failed:", e)