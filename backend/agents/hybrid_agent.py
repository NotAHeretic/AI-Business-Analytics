
from backend.agents.sql_agent import sql_agent
from backend.agents.rag_agent import rag_agent
from backend.rag.answer_generator import validate_citations
from backend.services.gemini_service import generate_response


def extract_subquestion(question, target):
    """Extract the relevant part of a hybrid question."""

    if target == "structured database and SQL":
        instruction = """
Extract only questions answerable using structured database
columns, numerical metrics, aggregations, filters or rankings.

Exclude questions about uploaded documents, annual reports,
document contents, risks or textual evidence.
"""

    elif target == "uploaded documents and document evidence":
        instruction = """
Extract only questions about uploaded documents, annual reports,
reports, policies, risks or textual evidence.

Exclude questions about sales dataset calculations, customer
rankings, regional performance or database aggregations.
"""

    else:
        raise ValueError("Unknown question target.")

    prompt = f"""
You are a question decomposition assistant.

{instruction}

Rules:
1. Preserve the original meaning.
2. Return only the relevant question.
3. Never return a question belonging to the other category.
4. If no relevant question exists, return exactly NONE.
5. Do not answer the question.

USER QUESTION:
{question}

EXTRACTED QUESTION:
"""

    result = generate_response(prompt).strip()

    if result.upper() == "NONE":
        return None

    return result


def hybrid_agent(state):
    """Combine structured SQL analytics with document RAG."""

    question = state["question"]

    # Extract separate questions for SQL and document retrieval.
    sql_question = extract_subquestion(
        question,
        "structured database and SQL"
    )

    document_question = extract_subquestion(
        question,
        "uploaded documents and document evidence"
    )

    # Run SQL only when a structured-data question exists.
    if sql_question:
        sql_result = sql_agent({
            **state,
            "question": sql_question
        })
    else:
        sql_result = {
            "answer": "No structured-data question was identified.",
            "analytics_data": {}
        }

    # Run RAG only when a document-related question exists.
    if document_question:
        rag_result = rag_agent({
            **state,
            "question": document_question
        })
    else:
        rag_result = {
            "answer": "No document-related question was identified.",
            "sources": []
        }

    analytics_data = sql_result.get("analytics_data", {})
    sql_answer = sql_result.get("answer", "")

    document_answer = rag_result.get("answer", "")
    document_sources = rag_result.get("sources", [])

    prompt = f"""
You are an AI business intelligence analyst.

Answer the user's original question using the supplied
structured business data and uploaded document evidence.

ORIGINAL USER QUESTION:
{question}

STRUCTURED DATA QUESTION:
{sql_question}

STRUCTURED ANALYTICS:
{analytics_data}

STRUCTURED ANALYTICS INTERPRETATION:
{sql_answer}

DOCUMENT QUESTION:
{document_question}

DOCUMENT INFORMATION:
{document_answer}

DOCUMENT SOURCES:
{document_sources}

STRICT RULES:

1. Use only the supplied structured analytics and document evidence.
2. Do not invent numerical values, facts or business targets.
3. Clearly distinguish structured dataset findings from document findings.
4. Do not compare unrelated businesses or reporting periods.
5. If either source lacks relevant information, explicitly state that limitation.
6. Cite document-based factual claims using supplied filenames and page numbers.
7. Do not invent citations.
8. Do not make unsupported recommendations.
9. Do not treat an unsupported result from one source as proof
   that the other source also lacks the information.
10. If document evidence does not answer the document question,
    explicitly state that the information was not found.
11. Never use general knowledge to fill gaps in retrieved evidence.

Provide a clear and structured answer.
"""

    answer = generate_response(prompt)

    # Keep only citations matching retrieved document pages.
    answer = validate_citations(answer, document_sources)

    return {
        "answer": answer,
        "sources": document_sources,
        "analytics_data": analytics_data
    }
