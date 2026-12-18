
from backend.services.gemini_service import generate_response


def classify_question(state):
    question = state["question"]

    prompt = f"""
You are a question classifier for a business intelligence platform.

Classify the user's question into exactly one category:

1. sql:
   Questions about structured business data such as sales, profit,
   orders, products, customers, regions, categories, and trends.

2. rag:
   Questions about information contained in uploaded documents,
   reports, policies, and annual reports.

3. hybrid:
   Questions requiring both structured business data and
   information from uploaded documents.

Return only one word: sql, rag, or hybrid.

User question:
{question}
"""

    result = generate_response(prompt).strip().lower()

    if result not in {"sql", "rag", "hybrid"}:
        result = "rag"

    return {"route": result}
