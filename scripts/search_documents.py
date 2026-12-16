
import os

import psycopg
from dotenv import load_dotenv
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

model = SentenceTransformer(MODEL_NAME, device="cpu")


def search_documents(question, limit=5):
    if not DATABASE_URL:
        raise ValueError("DATABASE_URL not found in .env")

    # Convert the question into a 384-dimensional embedding.
    query_embedding = model.encode(
        question,
        normalize_embeddings=True
    )

    with psycopg.connect(DATABASE_URL) as conn:
        register_vector(conn)

        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    d.filename,
                    dc.page_number,
                    dc.content,
                    1 - (dc.embedding <=> %s) AS similarity
                FROM document_chunks dc
                JOIN documents d
                    ON d.id = dc.document_id
                ORDER BY dc.embedding <=> %s
                LIMIT %s;
                """,
                (query_embedding, query_embedding, limit)
            )

            results = cur.fetchall()

    return results


if __name__ == "__main__":
    question = input("Enter your question: ")

    results = search_documents(question)

    print("\nRelevant document chunks:\n")

    for filename, page, content, similarity in results:
        print(f"Document: {filename}")
        print(f"Page: {page}")
        print(f"Similarity: {similarity:.4f}")
        print(f"Content:\n{content}")
        print("-" * 70)
