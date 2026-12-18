
from backend.agents.sql_agent import sql_agent
from backend.agents.rag_agent import rag_agent
from backend.services.gemini_service import generate_response


def hybrid_agent(state):
    sql_result = sql_agent(state)
    rag_result = rag_agent(state)

    prompt = f"""
You are an AI business intelligence analyst.

Answer the user's question using both structured business
analytics and uploaded document information.

STRUCTURED ANALYTICS:
{sql_result["analytics_data"]}

DOCUMENT INFORMATION:
{rag_result["answer"]}

DOCUMENT SOURCES:
{rag_result["sources"]}

USER QUESTION:
{state["question"]}

RULES:
- Combine both sources where relevant.
- Do not invent facts or figures.
- Distinguish business data from document information.
- Identify any differences in reporting periods.
- Include document citations where applicable.
"""

    answer = generate_response(prompt)

    return {
        "answer": answer,
        "sources": rag_result["sources"],
        "analytics_data": sql_result["analytics_data"]
    }
