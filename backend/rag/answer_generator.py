
import os

from dotenv import load_dotenv
from google import genai

from backend.rag.retriever import search_documents

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = os.getenv("GEMINI_MODEL")


def answer_question(question, limit=5):
    if not GEMINI_API_KEY or not GEMINI_MODEL:
        raise ValueError("Gemini configuration missing from .env")

    # Retrieve relevant document chunks.
    results = search_documents(question, limit)

    if not results:
        return {
            "answer": "No relevant information was found in the uploaded documents.",
            "sources": []
        }

    # Build context from retrieved chunks.
    context_parts = []
    sources = []

    for filename, page, content, similarity in results:
        context_parts.append(
            f"Document: {filename}\n"
            f"Page: {page}\n"
            f"Content: {content}"
        )

        sources.append({
            "filename": filename,
            "page": page,
            "similarity": round(float(similarity), 4)
        })

    context = "\n\n---\n\n".join(context_parts)

    prompt = f"""
You are a business intelligence assistant.

Answer the user's question using only the provided document context.

Rules:
1. Do not invent facts or unsupported information.
2. If the context does not contain the answer, clearly say so.
3. Keep the answer clear and factual.
4. Cite the source filename and page number for factual claims.
5. Do not use outside knowledge.

Document Context:
{context}

User Question:
{question}

Answer:
"""

    client = genai.Client(api_key=GEMINI_API_KEY)

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=prompt
    )

    return {
        "answer": response.text,
        "sources": sources
    }
