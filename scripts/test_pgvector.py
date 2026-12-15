import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

try:
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            cur.execute(
                "SELECT extversion FROM pg_extension WHERE extname = 'vector';"
            )
            version = cur.fetchone()[0]

            print("pgvector enabled successfully")
            print("pgvector version:", version)

except Exception as e:
    print("pgvector setup failed:", e)