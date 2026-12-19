
from backend.agents.sql_agent import validate_sql

queries = [
    "SELECT * INTO backup_sales FROM sales",
    "SELECT * FROM sales FOR UPDATE",
    "SELECT pg_sleep(20) FROM sales"
]

for query in queries:
    print("\nQUERY:", query)

    try:
        result = validate_sql(query)
        print("ACCEPTED:", result)
    except ValueError as error:
        print("REJECTED:", error)
