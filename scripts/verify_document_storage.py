import os
import psycopg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

with psycopg.connect(DATABASE_URL) as conn:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT
                d.filename,
                COUNT(dc.id) AS total_chunks,
                COUNT(dc.embedding) AS embedded_chunks,
                MIN(dc.page_number) AS first_page,
                MAX(dc.page_number) AS last_page
            FROM documents d
            JOIN document_chunks dc
                ON d.id = dc.document_id
            WHERE d.id = 1
            GROUP BY d.id, d.filename;
        """)

        result = cur.fetchone()

        if result:
            print("Filename:", result[0])
            print("Total chunks:", result[1])
            print("Chunks with embeddings:", result[2])
            print("First page:", result[3])
            print("Last page:", result[4])
        else:
            print("Document not found.")