import pandas as pd
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

EXPECTED_COLUMNS = [
    "date_time",
    "id",
    "type",
    "subtype",
    "location",
    "description",
    "last_updated"
]

DATE_COLUMNS = [
    "date_time",
    "last_updated"
]

def validate_data(df):

    logging.info("Starting data validation...")

    if df.empty:
        raise ValueError("Dataset is empty")

    missing_columns = [
        col for col in EXPECTED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    logging.info("Schema validation successful")

    report = {}

    report["total_records"] = len(df)

    report["total_columns"] = len(df.columns)

    report["missing_values"] = df.isnull().sum().to_dict()

    report["duplicate_ids"] = int(
        df["id"].duplicated().sum()
    )

    report["missing_ids"] = int(
        df["id"].isnull().sum()
    )

    report["invalid_dates"] = {}

    for col in DATE_COLUMNS:

        parsed_dates = pd.to_datetime(
            df[col],
            errors="coerce"
        )

        invalid_count = int(
            (df[col].notna() & parsed_dates.isna()).sum()
        )

        report["invalid_dates"][col] = invalid_count

    report["empty_strings"] = {}

    for col in EXPECTED_COLUMNS:

        empty_count = int(
            df[col]
            .astype("string")
            .str.strip()
            .eq("")
            .sum()
        )

        report["empty_strings"][col] = empty_count

    logging.info("Data quality report generated")

    print("\n========== DATA QUALITY REPORT ==========")

    print(f"Total Records: {report['total_records']}")

    print(f"Total Columns: {report['total_columns']}")

    print("\nMissing Values:")
    for col, count in report["missing_values"].items():
        print(f"{col}: {count}")

    print("\nDuplicate Incident IDs:")
    print(report["duplicate_ids"])

    print("\nMissing Incident IDs:")
    print(report["missing_ids"])

    print("\nInvalid Dates:")
    for col, count in report["invalid_dates"].items():
        print(f"{col}: {count}")

    print("\nEmpty Strings:")
    for col, count in report["empty_strings"].items():
        print(f"{col}: {count}")

    print("\n=========================================")

    if report["duplicate_ids"] > 0:
        logging.warning("Duplicate incident IDs detected")

    if report["missing_ids"] > 0:
        logging.warning("Missing incident IDs detected")

    if any(report["invalid_dates"].values()):
        logging.warning("Invalid date values detected")

    logging.info("Data validation completed")

    return df

if __name__ == "__main__":

    from extract import extract_data

    raw_data = extract_data()

    validated_data = validate_data(raw_data)

    print("\nValidation completed successfully!")