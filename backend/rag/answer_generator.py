
import re

from backend.rag.retriever import search_documents
from backend.services.gemini_service import generate_response


CITATION_PATTERN = re.compile(
    r"\[Source:\s*`?([^,\]]+?)`?,\s*Page:\s*([\d,\s]+)\]",
    re.IGNORECASE
)


def validate_citations(response_text, sources):
    """Keep only citations that match retrieved document pages."""

    allowed_sources = {
        (source["filename"], source["page"])
        for source in sources
    }

    def replace_citation(match):
        filename = match.group(1).strip().strip("`").strip()

        page_numbers = [
            int(page.strip())
            for page in match.group(2).split(",")
            if page.strip().isdigit()
        ]

        valid_pages = []
        seen_pages = set()

        for page in page_numbers:
            key = (filename, page)

            if key in allowed_sources and page not in seen_pages:
                valid_pages.append(page)
                seen_pages.add(page)

        if not valid_pages:
            return ""

        pages = ", ".join(str(page) for page in valid_pages)

        return f"[Source: {filename}, Page: {pages}]"

    return CITATION_PATTERN.sub(replace_citation, response_text)


def answer_question(question, limit=5):
    results = search_documents(question, limit)

    if not results:
        return {
            "answer": "No relevant information was found in the uploaded documents.",
            "sources": []
        }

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
You are an AI business intelligence assistant.

Answer the user's question using only the provided document context.

RULES:

1. Accuracy:
   - Never invent facts, figures, or explanations.
   - If the context does not contain sufficient information, say so.
   - Do not use outside knowledge.

2. Numerical questions:
   - Preserve original units and reporting periods.
   - Use exact figures from the document.
   - Perform calculations only when the required figures are available.
   - Clearly explain calculated values.

3. Comparison questions:
   - Identify the exact categories or metrics requested.
   - Aggregate subcategories when supported by the context.
   - Present comparisons in tables where appropriate.
   - Calculate differences and ratios when supported.

4. Business analysis:
   - Distinguish reported facts from calculated results.
   - Avoid unsupported recommendations.

5. Sources:
   - Cite factual claims using this exact format:
     [Source: filename, Page: page_number]
   - Use only filenames and page numbers present in the context.
   - Do not invent citations.

DOCUMENT CONTEXT:
{context}

USER QUESTION:
{question}

ANSWER:
"""

    response_text = generate_response(prompt)

    validated_answer = validate_citations(
        response_text,
        sources
    )

    return {
        "answer": validated_answer,
        "sources": sources
    }
