from backend.services.database_service import get_db_connection
from backend.services.embedding_service import generate_embedding


def search_documents(question, limit=5):
    query_embedding = generate_embedding(question)

    with get_db_connection() as conn:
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
                WHERE 1 - (dc.embedding <=> %s) >= %s
                ORDER BY dc.embedding <=> %s
                LIMIT %s;
                """,
                (query_embedding, query_embedding, 0.35, query_embedding, limit)
            )

            results = cur.fetchall()

    return results