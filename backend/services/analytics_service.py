
from backend.services.database_service import get_db_connection


def get_total_sales():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    COALESCE(SUM(sales), 0),
                    COALESCE(SUM(profit), 0),
                    COALESCE(SUM(quantity), 0),
                    COUNT(DISTINCT order_id)
                FROM sales;
            """)

            result = cur.fetchone()

    return {
        "total_sales": float(result[0]),
        "total_profit": float(result[1]),
        "total_quantity": result[2],
        "total_orders": result[3]
    }


def get_sales_by_category():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    category,
                    SUM(sales),
                    SUM(profit),
                    SUM(quantity)
                FROM sales
                GROUP BY category
                ORDER BY SUM(sales) DESC;
            """)

            results = cur.fetchall()

    return [
        {
            "category": row[0],
            "total_sales": float(row[1]),
            "total_profit": float(row[2]),
            "total_quantity": row[3]
        }
        for row in results
    ]


def get_sales_by_region():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    region,
                    SUM(sales),
                    SUM(profit),
                    COUNT(DISTINCT order_id)
                FROM sales
                GROUP BY region
                ORDER BY SUM(sales) DESC;
            """)

            results = cur.fetchall()

    return [
        {
            "region": row[0],
            "total_sales": float(row[1]),
            "total_profit": float(row[2]),
            "total_orders": row[3]
        }
        for row in results
    ]


def get_monthly_sales():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    DATE_TRUNC('month', order_date)::date,
                    SUM(sales),
                    SUM(profit)
                FROM sales
                GROUP BY DATE_TRUNC('month', order_date)
                ORDER BY DATE_TRUNC('month', order_date);
            """)

            results = cur.fetchall()

    return [
        {
            "month": row[0].strftime("%Y-%m"),
            "total_sales": float(row[1]),
            "total_profit": float(row[2])
        }
        for row in results
    ]


def get_sales_by_subcategory():
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    category,
                    sub_category,
                    SUM(sales),
                    SUM(profit),
                    SUM(quantity)
                FROM sales
                GROUP BY category, sub_category
                ORDER BY SUM(profit) DESC;
            """)

            results = cur.fetchall()

    return [
        {
            "category": row[0],
            "sub_category": row[1],
            "total_sales": float(row[2]),
            "total_profit": float(row[3]),
            "total_quantity": row[4]
        }
        for row in results
    ]


def get_product_performance(limit=10):
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    product_id,
                    product_name,
                    category,
                    sub_category,
                    SUM(sales),
                    SUM(profit),
                    SUM(quantity)
                FROM sales
                GROUP BY
                    product_id,
                    product_name,
                    category,
                    sub_category
                ORDER BY SUM(profit) DESC
                LIMIT %s;
            """, (limit,))

            results = cur.fetchall()

    return [
        {
            "product_id": row[0],
            "product_name": row[1],
            "category": row[2],
            "sub_category": row[3],
            "total_sales": float(row[4]),
            "total_profit": float(row[5]),
            "total_quantity": row[6]
        }
        for row in results
    ]


def get_worst_performing_products(limit=10):
    with get_db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    product_id,
                    product_name,
                    category,
                    sub_category,
                    SUM(sales),
                    SUM(profit),
                    SUM(quantity)
                FROM sales
                GROUP BY
                    product_id,
                    product_name,
                    category,
                    sub_category
                HAVING SUM(profit) < 0
                ORDER BY SUM(profit) ASC
                LIMIT %s;
            """, (limit,))

            results = cur.fetchall()

    return [
        {
            "product_id": row[0],
            "product_name": row[1],
            "category": row[2],
            "sub_category": row[3],
            "total_sales": float(row[4]),
            "total_profit": float(row[5]),
            "total_quantity": row[6]
        }
        for row in results
    ]
