
import os
import pandas as pd
import psycopg
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
CSV_PATH = "data/raw/superstore.csv"

try:
    df = pd.read_csv(CSV_PATH, encoding="latin1")

    df.columns = [
    column.strip().lower().replace(" ", "_").replace("-", "_")
    for column in df.columns
    ]

    df["order_date"] = pd.to_datetime(
        df["order_date"], format="mixed"
    ).dt.date

    df["ship_date"] = pd.to_datetime(
        df["ship_date"], format="mixed"
    ).dt.date

    records = df.where(pd.notnull(df), None).values.tolist()

    columns = ", ".join(df.columns)
    placeholders = ", ".join(["%s"] * len(df.columns))

    query = f"""
        INSERT INTO sales ({columns})
        VALUES ({placeholders})
        ON CONFLICT (row_id) DO NOTHING
    """

    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.executemany(query, records)

        print("CSV ingestion completed successfully.")

except Exception as e:
    print("CSV ingestion failed:", e)
