
import re

from backend.rag.retriever import search_documents
from backend.services.gemini_service import generate_response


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
   - Multiple pages can be cited as:
     [Source: filename, Page: 25, 38]
   - Use only filenames and page numbers present in the context.
   - Do not invent citations.

DOCUMENT CONTEXT:
{context}

USER QUESTION:
{question}

ANSWER:
"""

    response_text = generate_response(prompt)

    # Extract citations, including multiple page numbers.
    citations = re.findall(
        r"\[Source:\s*(.*?),\s*Page:\s*([\d,\s]+)\]",
        response_text,
        re.IGNORECASE
    )

    cited_pages = set()

    for filename, page_numbers in citations:
        for page in page_numbers.split(","):
            page = page.strip()

            if page.isdigit():
                cited_pages.add((filename.strip(), int(page)))

    # Keep matching citations and remove duplicate source pages.
    relevant_sources = []
    seen_sources = set()

    for source in sources:
        key = (source["filename"], source["page"])

        if key in cited_pages and key not in seen_sources:
            relevant_sources.append(source)
            seen_sources.add(key)

    return {
        "answer": response_text,
        "sources": relevant_sources
    }
