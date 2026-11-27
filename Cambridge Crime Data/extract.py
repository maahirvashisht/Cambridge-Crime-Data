
import pandas as pd
from sodapy import Socrata
from dotenv import load_dotenv
from pathlib import Path
import os
import logging

load_dotenv(Path(__file__).resolve().parent / ".env")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

DOMAIN = os.getenv("SOCRATA_DOMAIN", "data.cambridgema.gov")
DATASET_ID = os.getenv("SOCRATA_DATASET_ID", "3gki-wyrb")
APP_TOKEN = os.getenv("SOCRATA_APP_TOKEN") or None


def extract_data():

    logging.info("Connecting to Cambridge Police API...")

    client = Socrata(
        DOMAIN,
        APP_TOKEN,
        timeout=60
    )

    try:

        results = client.get_all(
            DATASET_ID,
            order=":id ASC"
        )

        df = pd.DataFrame.from_records(results)

        if df.empty:
            raise ValueError("API returned an empty dataset")

        logging.info("Data extraction successful")
        logging.info("Total records extracted: %s", len(df))
        logging.info("Total columns: %s", len(df.columns))

        return df

    except Exception:
        logging.exception("Data extraction failed")
        raise

    finally:
        client.close()


if __name__ == "__main__":

    raw_data = extract_data()

    print("\nDataset Shape:")
    print(raw_data.shape)

    print("\nColumn Names:")
    print(raw_data.columns.tolist())

    print("\nFirst Five Records:")
    print(raw_data.head())
