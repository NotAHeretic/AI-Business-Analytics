
import re
from datetime import date, datetime
from decimal import Decimal

import sqlglot
from sqlglot import exp

from backend.services.database_service import get_db_connection
from backend.services.gemini_service import generate_response


SALES_COLUMNS = {
    "row_id": "INTEGER",
    "order_id": "VARCHAR",
    "order_date": "DATE",
    "ship_date": "DATE",
    "ship_mode": "VARCHAR",
    "customer_id": "VARCHAR",
    "customer_name": "VARCHAR",
    "segment": "VARCHAR",
    "country": "VARCHAR",
    "city": "VARCHAR",
    "state": "VARCHAR",
    "postal_code": "INTEGER",
    "region": "VARCHAR",
    "product_id": "VARCHAR",
    "category": "VARCHAR",
    "sub_category": "VARCHAR",
    "product_name": "TEXT",
    "sales": "NUMERIC",
    "quantity": "INTEGER",
    "discount": "NUMERIC",
    "profit": "NUMERIC"
}


ALLOWED_FUNCTIONS = {
    "COUNT",
    "SUM",
    "AVG",
    "MIN",
    "MAX",
    "ROUND",
    "COALESCE",
    "DATE_TRUNC",
    "EXTRACT"
}


MAX_RESULT_ROWS = 100


def get_available_tables():
    """
    Retrieve the original sales table and registered CSV datasets.

    Only tables registered in uploaded_datasets are made available
    to the SQL agent.
    """

    available_tables = {
        "sales": {
            "description": "Original Superstore sales dataset",
            "columns": SALES_COLUMNS
        }
    }

    with get_db_connection() as conn:
        with conn.cursor() as cur:

            cur.execute(
                """
                SELECT table_name, filename
                FROM uploaded_datasets
                ORDER BY uploaded_at DESC
                """
            )

            datasets = cur.fetchall()

            for table_name, filename in datasets:

                # Only accept generated dataset table names.
                if not re.fullmatch(
                    r"dataset_[a-f0-9]{16}",
                    table_name
                ):
                    continue

                cur.execute(
                    """
                    SELECT column_name, data_type
                    FROM information_schema.columns
                    WHERE table_schema = current_schema()
                    AND table_name = %s
                    ORDER BY ordinal_position
                    """,
                    (table_name,)
                )

                column_rows = cur.fetchall()

                if not column_rows:
                    continue

                columns = {
                    column_name: data_type
                    for column_name, data_type in column_rows
                }

                available_tables[table_name] = {
                    "description": f"Uploaded CSV dataset: {filename}",
                    "columns": columns
                }

    return available_tables


def build_schema_context(available_tables):
    """Build the database schema description for Gemini."""

    schema_parts = []

    for table_name, table_info in available_tables.items():

        schema_parts.append(
            f"Table: {table_name}\n"
            f"Description: {table_info['description']}\n"
            "Columns:"
        )

        for column_name, data_type in table_info["columns"].items():
            schema_parts.append(
                f"- {column_name}: {data_type}"
            )

        schema_parts.append("")

    return "\n".join(schema_parts)


def generate_sql(question, available_tables=None):
    """Generate SQL only when the available schema supports the question."""

    if available_tables is None:
        available_tables = get_available_tables()

    schema = build_schema_context(available_tables)

    prompt = f"""
You are a PostgreSQL query generator.

Determine whether the user's question can be answered
using ONLY the database schema below.

DATABASE SCHEMA:
{schema}

SUPPORT CHECK:
1. Identify the exact metric and information requested.
2. Check whether the required columns exist.
3. Do not substitute a different metric.
4. Do not interpret an unrelated column as the requested metric.
5. If the requested information cannot be derived from the
   available columns, return exactly: UNSUPPORTED.
6. Do not generate SQL for unsupported questions.

SQL RULES:
1. Use only the tables and columns listed in the schema.
2. Use exactly one table in each query.
3. Generate PostgreSQL-compatible SELECT queries.
4. Use correct aggregations and GROUP BY clauses.
5. Use order_date for sales time periods when querying sales.
6. Include aggregated metrics in SELECT with clear aliases.
7. Use ORDER BY and LIMIT for ranking questions.
8. Do not use joins, subqueries, CTEs or UNION.
9. Do not invent columns or tables.
10. Do not use INSERT, UPDATE, DELETE, DROP or other
    data-modification statements.
11. Return only SQL without Markdown or explanations.

Examples:

Question: What is the average employee salary?
Response: UNSUPPORTED

Question: What is the total sales in 2016?
Response: SELECT SUM(sales) AS total_sales FROM sales
WHERE EXTRACT(YEAR FROM order_date) = 2016

Question: Which 5 customers generated the highest sales?
Response: SELECT customer_name, SUM(sales) AS total_sales
FROM sales GROUP BY customer_name
ORDER BY total_sales DESC LIMIT 5

USER QUESTION:
{question}

RESPONSE:
"""

    response = generate_response(prompt).strip()

    response = re.sub(
        r"^```(?:sql)?\s*",
        "",
        response,
        flags=re.IGNORECASE
    )

    response = re.sub(r"\s*```$", "", response)

    response = response.strip()

    if response.upper() == "UNSUPPORTED":
        return "UNSUPPORTED"

    return response


def validate_sql(query, available_tables=None):
    """Validate generated SQL against registered tables and columns."""

    if available_tables is None:
        available_tables = get_available_tables()

    try:
        statements = sqlglot.parse(query, read="postgres")
    except Exception as error:
        raise ValueError(
            "Generated SQL could not be parsed."
        ) from error

    if len(statements) != 1 or statements[0] is None:
        raise ValueError("Only one SQL statement is allowed.")

    expression = statements[0]

    if not isinstance(expression, exp.Select):
        raise ValueError("Only SELECT queries are allowed.")

    # Reject row-locking clauses.
    if expression.args.get("locks"):
        raise ValueError("Row-locking clauses are not allowed.")

    # Reject unsupported SQL structures.
    forbidden_nodes = (
        exp.Join,
        exp.Subquery,
        exp.CTE,
        exp.Union
    )

    for node_type in forbidden_nodes:
        if expression.find(node_type):
            raise ValueError("Unsupported SQL structure detected.")

    tables = list(expression.find_all(exp.Table))

    if len(tables) != 1:
        raise ValueError("Query must reference exactly one table.")

    table = tables[0]
    table_name = table.name.lower()

    # Reject schemas, catalogs and table aliases.
    if table.db or table.catalog or table.args.get("alias"):
        raise ValueError("Qualified tables and table aliases are not allowed.")

    if table_name not in available_tables:
        raise ValueError("The requested table is not registered.")

    allowed_columns = {
        column.lower()
        for column in available_tables[table_name]["columns"]
    }

    select_aliases = {
        item.alias.lower()
        for item in expression.expressions
        if item.alias
    }

    for column in expression.find_all(exp.Column):

        column_name = column.name.lower()

        if column.table and column.table.lower() != table_name:
            raise ValueError("Invalid table reference.")

        if (
            column_name not in allowed_columns
            and column_name not in select_aliases
        ):
            raise ValueError(f"Unknown column: {column.name}")

    # Validate SQL functions.
    for function in expression.find_all(exp.Func):

        function_name = function.sql_name().upper()

        if function_name not in ALLOWED_FUNCTIONS:
            raise ValueError(
                f"SQL function is not allowed: {function_name}"
            )

    # Enforce a maximum result size.
    limit = expression.args.get("limit")

    if limit is None:
        expression.limit(MAX_RESULT_ROWS, copy=False)

    else:
        limit_value = limit.expression

        if (
            not isinstance(limit_value, exp.Literal)
            or limit_value.is_string
        ):
            raise ValueError("LIMIT must be a numeric literal.")

        if not limit_value.is_int:
            raise ValueError("LIMIT must be an integer.")

        if int(limit_value.this) > MAX_RESULT_ROWS:
            expression.set(
                "limit",
                exp.Limit(
                    expression=exp.Literal.number(MAX_RESULT_ROWS)
                )
            )

    return expression.sql(dialect="postgres")


def convert_value(value):
    """Convert database values into JSON-compatible values."""

    if isinstance(value, Decimal):
        return float(value)

    if isinstance(value, (date, datetime)):
        return value.isoformat()

    return value


def execute_sql(query):
    """Execute SQL in a read-only transaction."""

    with get_db_connection() as conn:
        with conn.cursor() as cur:

            cur.execute("SET TRANSACTION READ ONLY")
            cur.execute("SET LOCAL statement_timeout = '10s'")

            cur.execute(query)

            if cur.description is None:
                raise ValueError("Query did not return results.")

            columns = [
                description.name
                for description in cur.description
            ]

            rows = cur.fetchmany(MAX_RESULT_ROWS)

    results = [
        {
            columns[index]: convert_value(value)
            for index, value in enumerate(row)
        }
        for row in rows
    ]

    return {
        "columns": columns,
        "rows": results,
        "row_count": len(results)
    }


def sql_agent(state):
    """Run the complete natural-language SQL workflow."""

    question = state["question"]

    try:
        available_tables = get_available_tables()

        generated_sql = generate_sql(
            question,
            available_tables
        )

        if generated_sql == "UNSUPPORTED":
            return {
                "answer": (
                    "The requested information cannot be determined "
                    "from the available datasets. The datasets do not "
                    "contain the required information."
                ),
                "analytics_data": {
                    "status": "unsupported"
                }
            }

        validated_sql = validate_sql(
            generated_sql,
            available_tables
        )

        query_results = execute_sql(validated_sql)

        prompt = f"""
You are an AI business intelligence analyst.

Answer the user's question using only the SQL query results.

USER QUESTION:
{question}

EXECUTED SQL:
{validated_sql}

QUERY RESULTS:
{query_results}

RULES:
1. Use only the supplied query results.
2. Do not invent figures or facts.
3. Explain the results clearly.
4. If no rows were returned, say no matching data was found.
5. Preserve units and the meaning of returned values.
6. Do not claim that the results contain unavailable information.

Provide a clear and structured answer.
"""

        answer = generate_response(prompt)

        return {
            "answer": answer,
            "analytics_data": {
                "sql": validated_sql,
                **query_results
            }
        }

    except Exception as error:
        return {
            "answer": f"Could not safely execute the query: {error}",
            "analytics_data": {
                "error": str(error)
            }
        }
