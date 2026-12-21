import numpy as np

from backend.services.analytics_service import get_monthly_sales


def detect_anomalies():
    monthly_data = get_monthly_sales()

    anomalies = []

    metrics = ["total_sales", "total_profit"]

    for metric in metrics:
        values = np.array(
            [month[metric] for month in monthly_data]
        )

        q1 = np.percentile(values, 25)
        q3 = np.percentile(values, 75)

        iqr = q3 - q1

        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr

        for month in monthly_data:
            value = month[metric]

            if value < lower_bound or value > upper_bound:
                anomalies.append({
                    "month": month["month"],
                    "metric": metric,
                    "value": value,
                    "type": (
                        "High" if value > upper_bound else "Low"
                    )
                })

    return {
        "total_anomalies": len(anomalies),
        "anomalies": anomalies
    }