
from backend.services.gemini_service import generate_response
from backend.services.analytics_service import (
    get_total_sales,
    get_sales_by_category,
    get_sales_by_region,
    get_monthly_sales,
    get_sales_by_subcategory,
    get_product_performance,
    get_worst_performing_products
)


def sql_agent(state):
    question = state["question"]

    analytics_data = {
        "total_sales": get_total_sales(),
        "sales_by_category": get_sales_by_category(),
        "sales_by_region": get_sales_by_region(),
        "monthly_sales": get_monthly_sales(),
        "sales_by_subcategory": get_sales_by_subcategory(),
        "top_products": get_product_performance(),
        "worst_products": get_worst_performing_products()
    }

    prompt = f"""
You are an AI business intelligence analyst.

Answer the user's question using only the supplied analytics data.

Rules:
- Do not invent figures or facts.
- Use exact values from the supplied data.
- Explain relevant trends and comparisons.
- Clearly identify negative profit and losses.
- If the data does not answer the question, say so.

Analytics data:
{analytics_data}

User question:
{question}

Provide a clear, structured answer.
"""

    answer = generate_response(prompt)

    return {
        "answer": answer,
        "analytics_data": analytics_data
    }
