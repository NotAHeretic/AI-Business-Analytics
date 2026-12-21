
import pymupdf

from langchain_text_splitters import RecursiveCharacterTextSplitter

from backend.services.database_service import get_db_connection
from backend.services.embedding_service import generate_embedding


CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200


def process_pdf(file_bytes, filename):
    """
    Extract, chunk, embed and store an uploaded PDF.
    """

    document = pymupdf.open(
        stream=file_bytes,
        filetype="pdf"
    )

    try:
        total_pages = document.page_count

        if total_pages == 0:
            raise ValueError("PDF contains no pages.")

        splitter = RecursiveCharacterTextSplitter(
            chunk_size=CHUNK_SIZE,
            chunk_overlap=CHUNK_OVERLAP,
            separators=["\n\n", "\n", " ", ""]
        )

        chunks = []

        for page_number, page in enumerate(document, start=1):
            page_text = page.get_text().strip()

            if not page_text:
                continue

            page_chunks = splitter.split_text(page_text)

            for chunk_index, content in enumerate(page_chunks):
                chunks.append({
                    "page_number": page_number,
                    "chunk_index": chunk_index,
                    "content": content
                })

    finally:
        document.close()

    if not chunks:
        raise ValueError("No readable text found in the PDF.")

    # Generate embeddings.
    embeddings = [
        generate_embedding(chunk["content"]).tolist()
        for chunk in chunks
    ]

    # Store document and chunks in one database transaction.
    with get_db_connection() as conn:
        with conn.cursor() as cur:

            # Replace an existing document with the same filename.
            cur.execute(
                "DELETE FROM documents WHERE filename = %s",
                (filename,)
            )

            cur.execute(
                """
                INSERT INTO documents (filename)
                VALUES (%s)
                RETURNING id
                """,
                (filename,)
            )

            document_id = cur.fetchone()[0]

            cur.executemany(
                """
                INSERT INTO document_chunks
                (
                    document_id,
                    page_number,
                    chunk_index,
                    content,
                    embedding
                )
                VALUES (%s, %s, %s, %s, %s)
                """,
                [
                    (
                        document_id,
                        chunk["page_number"],
                        chunk["chunk_index"],
                        chunk["content"],
                        embedding
                    )
                    for chunk, embedding in zip(chunks, embeddings)
                ]
            )

    return {
        "document_id": document_id,
        "filename": filename,
        "total_pages": total_pages,
        "total_chunks": len(chunks)
    }
