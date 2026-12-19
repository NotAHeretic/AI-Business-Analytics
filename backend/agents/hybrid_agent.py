from backend.agents.sql_agent import sql_agent
from backend.agents.rag_agent import rag_agent
from backend.services.gemini_service import generate_response


def calculate_business_metrics(analytics_data):
    """
    Calculate verified metrics from structured analytics data.
    """

    metrics = {}

    categories = analytics_data.get("sales_by_category", [])

    for category in categories:
        sales = category.get("total_sales", 0)
        profit = category.get("total_profit", 0)

        profit_margin = (
            (profit / sales) * 100
            if sales
            else 0
        )

        metrics.setdefault("category_performance", []).append({
            "category": category.get("category"),
            "total_sales": round(sales, 2),
            "total_profit": round(profit, 2),
            "profit_margin_percentage": round(profit_margin, 2)
        })

    regions = analytics_data.get("sales_by_region", [])

    if regions:
        highest_sales_region = max(
            regions,
            key=lambda item: item.get("total_sales", 0)
        )

        metrics["highest_sales_region"] = {
            "region": highest_sales_region["region"],
            "total_sales": round(
                highest_sales_region["total_sales"], 2
            )
        }

    return metrics


def hybrid_agent(state):
    sql_result = sql_agent(state)
    rag_result = rag_agent(state)

    analytics_data = sql_result.get("analytics_data", {})

    verified_metrics = calculate_business_metrics(
        analytics_data
    )

    document_answer = rag_result.get("answer", "")
    document_sources = rag_result.get("sources", [])

    prompt = f"""
You are an AI business intelligence analyst.

Analyze the user's question using the supplied structured
business data and uploaded document evidence.

STRUCTURED ANALYTICS:
{analytics_data}

PRECALCULATED AND VERIFIED METRICS:
{verified_metrics}

DOCUMENT INFORMATION:
{document_answer}

DOCUMENT SOURCES:
{document_sources}

USER QUESTION:
{state["question"]}

STRICT RULES:

1. Use only the supplied structured analytics and document evidence.

2. Treat the precalculated metrics as verified calculations.

3. Do not invent numerical values, business targets, or facts.

4. Do not calculate numerical comparisons using unrelated
   reporting periods or different businesses.

5. Clearly distinguish:
   - Structured dataset findings.
   - Document findings.
   - Calculated metrics.

6. If document information is missing or irrelevant,
   explicitly mention that limitation.

7. Do not claim that a document supports a statement unless
   the provided document information supports it.

8. Preserve document citations exactly as provided.

9. Do not make unsupported recommendations.

Provide a clear and structured answer.
"""

    answer = generate_response(prompt)

    return {
        "answer": answer,
        "sources": document_sources,
        "analytics_data": analytics_data
    }