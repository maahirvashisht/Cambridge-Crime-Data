import pandas as pd
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

def transform_data(df):

    logging.info("Starting data transformation...")

    df = df.copy()

    initial_records = len(df)

    required_columns = [
        "date_time",
        "id",
        "type",
        "subtype",
        "location",
        "description",
        "last_updated"
    ]

    missing_columns = [
        col for col in required_columns
        if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"Missing required columns: {missing_columns}"
        )

    df["id"] = df["id"].astype("string")

    text_columns = [
        "type",
        "subtype",
        "location",
        "description"
    ]

    for col in text_columns:

        df[col] = (
            df[col]
            .astype("string")
            .str.strip()
            .replace("", pd.NA)
        )

    df["subtype"] = df["subtype"].fillna("Unknown")

    df["description"] = df["description"].fillna(
        "Not provided"
    )

    df["date_time"] = pd.to_datetime(
        df["date_time"],
        errors="raise"
    )

    df["last_updated"] = pd.to_datetime(
        df["last_updated"],
        errors="raise"
    )

    duplicate_count = df["id"].duplicated().sum()

    if duplicate_count > 0:

        logging.warning(
            "Removing %s duplicate incident IDs",
            duplicate_count
        )

        df = df.drop_duplicates(
            subset=["id"],
            keep="last"
        )

    df["incident_date"] = df["date_time"].dt.normalize()

    df["incident_hour"] = df["date_time"].dt.hour

    df["day_of_week"] = df["date_time"].dt.day_name()

    df["incident_month"] = (
        df["date_time"].dt.to_period("M").astype("string")
    )

    df["incident_year"] = df["date_time"].dt.year

    df = df.reset_index(drop=True)

    logging.info("Data transformation completed")
    logging.info("Original records: %s", initial_records)
    logging.info("Final records: %s", len(df))
    logging.info("Records removed: %s", initial_records - len(df))
    logging.info("Final columns: %s", len(df.columns))

    return df

if __name__ == "__main__":

    from extract import extract_data
    from validate import validate_data

    raw_data = extract_data()
    validated_data = validate_data(raw_data)
    transformed_data = transform_data(validated_data)

    print("\n========== TRANSFORMED DATA ==========")

    print("\nDataset Shape:")
    print(transformed_data.shape)

    print("\nColumn Names:")
    print(transformed_data.columns.tolist())

    print("\nMissing Values:")
    print(transformed_data.isnull().sum())

    print("\nFirst Five Records:")
    print(transformed_data.head())

    print("\n======================================")