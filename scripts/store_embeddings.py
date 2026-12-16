
import json
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

INPUT_PATH = Path("data/processed/apple_2023_embeddings.json")
PDF_FILENAME = "apple_2023_annual_report.pdf"


def store_embeddings():
    if not DATABASE_URL:
        raise ValueError("DATABASE_URL not found in .env")

    chunks = json.loads(INPUT_PATH.read_text(encoding="utf-8"))

    if not chunks:
        raise ValueError("No embeddings found")

    for chunk in chunks:
        if len(chunk["embedding"]) != 384:
            raise ValueError("Invalid embedding dimensions")

    with psycopg.connect(DATABASE_URL) as conn:
        register_vector(conn)

        with conn.cursor() as cur:

            # Remove previous copy of this document.
            cur.execute(
                "DELETE FROM documents WHERE filename = %s",
                (PDF_FILENAME,)
            )

            # Insert document metadata.
            cur.execute(
                """
                INSERT INTO documents (filename)
                VALUES (%s)
                RETURNING id
                """,
                (PDF_FILENAME,)
            )

            document_id = cur.fetchone()[0]

            # Insert chunks and embeddings.
            cur.executemany(
                """
                INSERT INTO document_chunks
                (document_id, page_number, chunk_index, content, embedding)
                VALUES (%s, %s, %s, %s, %s)
                """,
                [
                    (
                        document_id,
                        chunk["page_number"],
                        chunk["chunk_index"],
                        chunk["content"],
                        chunk["embedding"]
                    )
                    for chunk in chunks
                ]
            )

        print("Document stored successfully.")
        print(f"Document ID: {document_id}")
        print(f"Chunks inserted: {len(chunks)}")


if __name__ == "__main__":
    store_embeddings()
