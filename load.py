import pandas as pd
import logging
import os

from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

load_dotenv(Path(__file__).resolve().parent / ".env")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

required_variables = [
    "POSTGRES_USER",
    "POSTGRES_PASSWORD",
    "POSTGRES_DB"
]

missing_variables = [
    variable for variable in required_variables
    if not os.getenv(variable)
]

if missing_variables:
    raise EnvironmentError(
        f"Missing environment variables: {missing_variables}"
    )

DB_URL = URL.create(
    drivername="postgresql+psycopg2",
    username=os.getenv("POSTGRES_USER"),
    password=os.getenv("POSTGRES_PASSWORD"),
    host=os.getenv("DB_HOST", "localhost"),
    port=int(os.getenv("DB_PORT", "5432")),
    database=os.getenv("POSTGRES_DB")
)
TABLE_NAME = "crime_incidents"
STAGING_TABLE = "crime_incidents_staging"

EXPECTED_COLUMNS = [
    "date_time",
    "id",
    "type",
    "subtype",
    "location",
    "description",
    "last_updated",
    "incident_date",
    "incident_hour",
    "day_of_week",
    "incident_month",
    "incident_year"
]


def create_table(conn):

    create_table_query = text("""
        CREATE TABLE IF NOT EXISTS crime_incidents (

            id TEXT PRIMARY KEY,

            date_time TIMESTAMP,

            "type" TEXT,

            subtype TEXT,

            location TEXT,

            description TEXT,

            last_updated TIMESTAMP,

            incident_date DATE,

            incident_hour SMALLINT,

            day_of_week TEXT,

            incident_month VARCHAR(7),

            incident_year SMALLINT

        );
    """)

    conn.execute(create_table_query)

    logging.info("PostgreSQL table verified")


def load_data(df):

    logging.info("Starting PostgreSQL data loading...")

    if df.empty:
        raise ValueError("Cannot load an empty DataFrame")

    missing_columns = [
        col for col in EXPECTED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    df = df[EXPECTED_COLUMNS].copy()

    if df["id"].isna().any():
        raise ValueError("Incident IDs cannot be NULL")

    if df["id"].duplicated().any():
        raise ValueError("Duplicate incident IDs found")

    engine = create_engine(
        DB_URL,
        pool_pre_ping=True
    )

    upsert_query = text("""
        INSERT INTO crime_incidents (
            id,
            date_time,
            "type",
            subtype,
            location,
            description,
            last_updated,
            incident_date,
            incident_hour,
            day_of_week,
            incident_month,
            incident_year
        )

        SELECT
            id,
            date_time,
            "type",
            subtype,
            location,
            description,
            last_updated,
            CAST(incident_date AS DATE),
            incident_hour,
            day_of_week,
            incident_month,
            incident_year

        FROM crime_incidents_staging

        ON CONFLICT (id)

        DO UPDATE SET

            date_time = EXCLUDED.date_time,
            "type" = EXCLUDED."type",
            subtype = EXCLUDED.subtype,
            location = EXCLUDED.location,
            description = EXCLUDED.description,
            last_updated = EXCLUDED.last_updated,
            incident_date = EXCLUDED.incident_date,
            incident_hour = EXCLUDED.incident_hour,
            day_of_week = EXCLUDED.day_of_week,
            incident_month = EXCLUDED.incident_month,
            incident_year = EXCLUDED.incident_year

        WHERE crime_incidents.last_updated
              IS DISTINCT FROM EXCLUDED.last_updated;
    """)

    try:

        with engine.begin() as conn:

            create_table(conn)

            df.to_sql(
                STAGING_TABLE,
                con=conn,
                if_exists="replace",
                index=False,
                chunksize=1000
            )

            logging.info("Staging table populated")

            result = conn.execute(upsert_query)

            affected_rows = result.rowcount

            conn.execute(
                text(f"DROP TABLE {STAGING_TABLE}")
            )

            total_records = conn.execute(
                text("SELECT COUNT(*) FROM crime_incidents")
            ).scalar_one()

        logging.info("Database loading completed")

        logging.info(
            "Inserted/updated records: %s",
            affected_rows
        )

        logging.info(
            "Total records in database: %s",
            total_records
        )

        return affected_rows

    except Exception:

        logging.exception("Database loading failed")
        raise

    finally:

        engine.dispose()


if __name__ == "__main__":

    from extract import extract_data
    from validate import validate_data
    from transform import transform_data

    logging.info("Starting complete ETL loading workflow")

    raw_data = extract_data()

    validated_data = validate_data(raw_data)

    transformed_data = transform_data(validated_data)

    load_data(transformed_data)

    logging.info("ETL loading workflow completed successfully")