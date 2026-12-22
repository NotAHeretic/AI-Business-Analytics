from backend.services.analytics_service import (
    get_total_sales,
    get_sales_by_category,
    get_sales_by_region,
    get_monthly_sales
)

from backend.services.anomaly_service import detect_anomalies
from backend.services.gemini_service import generate_response


def generate_business_insights():

    analytics_data = {
        "summary": get_total_sales(),
        "category_performance": get_sales_by_category(),
        "regional_performance": get_sales_by_region(),
        "monthly_sales": get_monthly_sales(),
        "anomalies": detect_anomalies()
    }

    prompt = f"""
    You are a business intelligence analyst.

    Analyze the following business data:

    {analytics_data}

    Generate 3 to 5 useful business insights.

    For each insight:
    1. Identify the observed trend or problem.
    2. Support it with actual numbers from the data.
    3. Explain its possible business impact.
    4. Suggest a practical action where appropriate.

    Rules:
    - Use only the supplied data.
    - Never invent numbers or trends.
    - Do not assume causes that are not supported by the data.
    - Clearly label hypotheses as possible explanations.
    - Recommendations must relate to observed results.
    - Keep language simple and concise.
    - Do not claim that a business problem has a specific cause unless the data directly establishes it.
    - Do not infer cash-flow, operational or customer behaviour from sales and profit figures alone.
    - Recommendations should be framed as suggestions to investigate, not conclusions.
    - Do not describe correlation or comparison as causation.
    - Only report numerical comparisons that can be calculated from the supplied data.
    """

    insights = generate_response(prompt)

    return {
        "insights": insights
    }