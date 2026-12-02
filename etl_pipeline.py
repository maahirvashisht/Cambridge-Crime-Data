import logging
import sys

from extract import extract_data
from load import load_data
from transform import transform_data
from validate import validate_data


def run_pipeline() -> int:
    """Run extract -> validate -> transform -> load. Returns rows inserted/updated."""
    logging.info("Step 1/4: Extracting data from Socrata...")
    raw_df = extract_data()

    logging.info("Step 2/4: Validating data...")
    validated_df = validate_data(raw_df)

    logging.info("Step 3/4: Transforming data...")
    clean_df = transform_data(validated_df)

    logging.info("Step 4/4: Loading data into PostgreSQL...")
    affected = load_data(clean_df)

    logging.info("Pipeline complete. Rows inserted/updated: %s", affected)
    return affected


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
    )
    try:
        run_pipeline()
    except Exception:
        logging.exception("Pipeline failed")
        sys.exit(1)