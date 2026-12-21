
import io
import re
import uuid
import hashlib

import pandas as pd

from psycopg import sql
from psycopg.types.json import Jsonb

from backend.services.database_service import get_db_connection


MAX_ROWS = 100_000
MAX_COLUMNS = 100


def normalize_column_name(name, existing_names):
    """Generate a safe and unique PostgreSQL column name."""

    name = str(name).strip().lower()
    name = re.sub(r"[^a-z0-9_]", "_", name)
    name = re.sub(r"_+", "_", name).strip("_")

    if not name:
        name = "column"

    if name[0].isdigit():
        name = f"col_{name}"

    name = name[:63]

    base_name = name
    counter = 1

    while name in existing_names:
        suffix = f"_{counter}"
        name = f"{base_name[:63 - len(suffix)]}{suffix}"
        counter += 1

    existing_names.add(name)
    return name


def get_postgres_type(series, column_name):
    """Map pandas column types to PostgreSQL types."""

    if "date" in column_name.lower():
        non_null = series.dropna()

        if not non_null.empty:
            parsed = pd.to_datetime(
                non_null,
                format="mixed",
                errors="coerce"
            )

            if parsed.notna().all():
                return "DATE"

    if pd.api.types.is_bool_dtype(series):
        return "BOOLEAN"

    if pd.api.types.is_integer_dtype(series):
        return "BIGINT"

    if pd.api.types.is_float_dtype(series):
        return "DOUBLE PRECISION"

    return "TEXT"


def convert_value(value):
    """Convert pandas values into database-compatible values."""

    if pd.isna(value):
        return None

    if hasattr(value, "item"):
        return value.item()

    return value


def process_csv(file_bytes, filename):
    """Validate and store a CSV as a separate PostgreSQL table."""

    if not file_bytes:
        raise ValueError("CSV file is empty.")

    # Generate a unique fingerprint for the uploaded file.
    file_hash = hashlib.sha256(file_bytes).hexdigest()

    # Read CSV.
    try:
        df = pd.read_csv(
            io.BytesIO(file_bytes),
            encoding="utf-8"
        )
    except UnicodeDecodeError:
        try:
            df = pd.read_csv(
                io.BytesIO(file_bytes),
                encoding="latin1"
            )
        except Exception as error:
            raise ValueError(
                "Could not read the CSV file."
            ) from error
    except Exception as error:
        raise ValueError(
            "Could not read the CSV file."
        ) from error

    if df.empty:
        raise ValueError("CSV contains no data rows.")

    if len(df) > MAX_ROWS:
        raise ValueError(
            f"CSV cannot contain more than {MAX_ROWS} rows."
        )

    if len(df.columns) > MAX_COLUMNS:
        raise ValueError(
            f"CSV cannot contain more than {MAX_COLUMNS} columns."
        )

    if df.columns.duplicated().any():
        raise ValueError("CSV contains duplicate column headers.")

    if any(not str(column).strip() for column in df.columns):
        raise ValueError("CSV contains empty column names.")

    # Generate safe, unique column names.
    existing_names = set()
    original_columns = list(df.columns)

    normalized_columns = [
        normalize_column_name(column, existing_names)
        for column in original_columns
    ]

    column_mapping = dict(
        zip(original_columns, normalized_columns)
    )

    df.columns = normalized_columns

    # Determine PostgreSQL column types.
    column_definitions = []

    for column in df.columns:
        postgres_type = get_postgres_type(
            df[column],
            column
        )

        if postgres_type == "DATE":
            df[column] = pd.to_datetime(
                df[column],
                format="mixed",
                errors="coerce"
            ).dt.date

        column_definitions.append(
            sql.SQL("{} {}").format(
                sql.Identifier(column),
                sql.SQL(postgres_type)
            )
        )

    # Convert records into database-compatible values.
    records = [
        tuple(convert_value(value) for value in row)
        for row in df.itertuples(index=False, name=None)
    ]

    # Generate a unique PostgreSQL table name.
    table_name = f"dataset_{uuid.uuid4().hex[:16]}"

    with get_db_connection() as conn:
        with conn.cursor() as cur:

            # Create metadata table if it does not exist.
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS uploaded_datasets (
                    id SERIAL PRIMARY KEY,
                    filename TEXT NOT NULL,
                    table_name VARCHAR(100) UNIQUE NOT NULL,
                    columns JSONB NOT NULL,
                    row_count INTEGER NOT NULL,
                    uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

            # Add hash column to existing metadata tables.
            cur.execute(
                """
                ALTER TABLE uploaded_datasets
                ADD COLUMN IF NOT EXISTS file_hash CHAR(64)
                """
            )

            # Ensure each non-null file hash is unique.
            cur.execute(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS
                idx_uploaded_datasets_file_hash
                ON uploaded_datasets (file_hash)
                WHERE file_hash IS NOT NULL
                """
            )

            # Check whether this exact file was uploaded before.
            cur.execute(
                """
                SELECT id, filename, table_name, row_count, columns
                FROM uploaded_datasets
                WHERE file_hash = %s
                """,
                (file_hash,)
            )

            existing_dataset = cur.fetchone()

            if existing_dataset:
                dataset_id, existing_filename, existing_table, row_count, columns = existing_dataset

                return {
                    "dataset_id": dataset_id,
                    "filename": existing_filename,
                    "table_name": existing_table,
                    "total_rows": row_count,
                    "total_columns": len(columns),
                    "columns": columns,
                    "duplicate": True,
                    "message": "This CSV dataset already exists."
                }

            # Create a separate table for this CSV.
            create_table_query = sql.SQL(
                "CREATE TABLE {} ({})"
            ).format(
                sql.Identifier(table_name),
                sql.SQL(", ").join(column_definitions)
            )

            cur.execute(create_table_query)

            # Insert CSV records.
            insert_query = sql.SQL(
                "INSERT INTO {} ({}) VALUES ({})"
            ).format(
                sql.Identifier(table_name),
                sql.SQL(", ").join(
                    sql.Identifier(column)
                    for column in df.columns
                ),
                sql.SQL(", ").join(
                    sql.Placeholder() for _ in df.columns
                )
            )

            cur.executemany(insert_query, records)

            # Save dataset metadata and file hash.
            cur.execute(
                """
                INSERT INTO uploaded_datasets
                (filename, table_name, columns, row_count, file_hash)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id
                """,
                (
                    filename,
                    table_name,
                    Jsonb(column_mapping),
                    len(df),
                    file_hash
                )
            )

            dataset_id = cur.fetchone()[0]

    return {
        "dataset_id": dataset_id,
        "filename": filename,
        "table_name": table_name,
        "total_rows": len(df),
        "total_columns": len(df.columns),
        "columns": column_mapping,
        "duplicate": False,
        "message": "CSV uploaded and stored successfully."
    }
