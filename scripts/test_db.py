
import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

try:
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT version(), current_database()")
            version, database = cur.fetchone()

            print("Database connection successful")
            print("Database:", database)
            print("PostgreSQL:", version.split(",")[0])

except Exception as e:
    print("Database connection failed:", e)
