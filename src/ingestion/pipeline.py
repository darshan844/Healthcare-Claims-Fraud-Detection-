"""Data ingestion and validation pipeline for healthcare claims."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

REQUIRED_COLUMNS = [
    "claim_id",
    "member_id",
    "provider_id",
    "claim_date",
    "diagnosis_code",
    "procedure_code",
    "billed_amount",
    "allowed_amount",
    "paid_amount",
    "place_of_service",
    "claim_type",
]

VALID_CLAIM_TYPES = {"inpatient", "outpatient", "pharmacy"}


def get_project_root() -> Path:
    """Return the project root directory."""
    return Path(__file__).resolve().parents[2]


def load_claims(raw_path: Path) -> pd.DataFrame:
    """Load claims CSV from disk."""
    print(f"[ingestion] Loading claims from {raw_path}")
    if not raw_path.exists():
        raise FileNotFoundError(f"Claims file not found: {raw_path}")
    return pd.read_csv(raw_path)


def validate_schema(df: pd.DataFrame) -> None:
    """Validate that required columns are present."""
    missing = set(REQUIRED_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")
    print("[ingestion] Schema validation passed.")


def clean_claims(df: pd.DataFrame) -> pd.DataFrame:
    """Clean and type-cast claims data, handling nulls and parsing dates."""
    print("[ingestion] Cleaning claims data...")
    cleaned = df.copy()

    # Drop rows missing critical identifiers
    before = len(cleaned)
    cleaned = cleaned.dropna(subset=["claim_id", "member_id", "provider_id", "claim_date"])
    dropped = before - len(cleaned)
    if dropped:
        print(f"[ingestion] Dropped {dropped} rows with null critical fields.")

    # Parse dates
    cleaned["claim_date"] = pd.to_datetime(cleaned["claim_date"], errors="coerce")
    invalid_dates = cleaned["claim_date"].isna().sum()
    if invalid_dates:
        print(f"[ingestion] Dropping {invalid_dates} rows with invalid dates.")
        cleaned = cleaned.dropna(subset=["claim_date"])

    # Numeric columns
    for col in ["billed_amount", "allowed_amount", "paid_amount"]:
        cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce").fillna(0.0)

    # Categorical cleanup
    cleaned["claim_type"] = (
        cleaned["claim_type"].astype(str).str.strip().str.lower()
    )
    invalid_types = ~cleaned["claim_type"].isin(VALID_CLAIM_TYPES)
    if invalid_types.any():
        print(f"[ingestion] Fixing {invalid_types.sum()} rows with invalid claim_type.")
        cleaned.loc[invalid_types, "claim_type"] = "outpatient"

    # Fill optional text fields
    for col in ["diagnosis_code", "procedure_code", "place_of_service"]:
        cleaned[col] = cleaned[col].fillna("UNKNOWN").astype(str)

    # Flag duplicates
    dup_mask = cleaned.duplicated(subset=["claim_id"], keep="first")
    cleaned["is_duplicate"] = dup_mask.astype(int)
    dup_count = dup_mask.sum()
    print(f"[ingestion] Flagged {dup_count} duplicate claim_ids.")

    # Remove duplicate rows (keep first occurrence)
    cleaned = cleaned.drop_duplicates(subset=["claim_id"], keep="first")

    print(f"[ingestion] Cleaned dataset: {len(cleaned):,} rows.")
    return cleaned


def save_processed(df: pd.DataFrame, output_path: Path) -> Path:
    """Save cleaned claims to processed data directory."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(output_path, index=False)
    print(f"[ingestion] Saved processed data to {output_path}")
    return output_path


def run_ingestion(
    raw_path: Path | None = None,
    output_path: Path | None = None,
) -> pd.DataFrame:
    """Run the full ingestion pipeline."""
    root = get_project_root()
    if raw_path is None:
        raw_path = root / "data" / "raw" / "claims.csv"
    if output_path is None:
        output_path = root / "data" / "processed" / "claims_clean.csv"

    print("[ingestion] Starting data ingestion pipeline...")
    df = load_claims(raw_path)
    validate_schema(df)
    cleaned = clean_claims(df)
    save_processed(cleaned, output_path)
    print("[ingestion] Ingestion complete.")
    return cleaned


if __name__ == "__main__":
    run_ingestion()
