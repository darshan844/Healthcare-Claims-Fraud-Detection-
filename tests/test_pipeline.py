"""Tests for the healthcare fraud detection pipeline."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

from src.features.engineer import build_member_features, build_provider_features
from src.ingestion.pipeline import clean_claims, validate_schema
from src.scoring.scorer import compute_fraud_score


@pytest.fixture
def sample_claims() -> pd.DataFrame:
    """Create a small sample claims DataFrame for testing."""
    return pd.DataFrame(
        {
            "claim_id": ["CLM001", "CLM002", "CLM003", "CLM004"],
            "member_id": ["M001", "M001", "M002", "M003"],
            "provider_id": ["P001", "P001", "P002", "P001"],
            "claim_date": pd.to_datetime(
                ["2024-06-01", "2024-06-15", "2024-06-20", "2024-06-25"]
            ),
            "diagnosis_code": ["E11.9", "I10", "J06.9", "M54.5"],
            "procedure_code": ["99213", "99214", "36415", "99215"],
            "billed_amount": [150.0, 6000.0, 200.0, 300.0],
            "allowed_amount": [120.0, 5000.0, 180.0, 250.0],
            "paid_amount": [100.0, 4500.0, 170.0, 240.0],
            "place_of_service": ["11", "21", "23", "11"],
            "claim_type": ["outpatient", "inpatient", "outpatient", "pharmacy"],
        }
    )


def test_validate_schema_passes(sample_claims: pd.DataFrame) -> None:
    """Schema validation should pass for valid claims data."""
    validate_schema(sample_claims)


def test_validate_schema_raises_on_missing_columns() -> None:
    """Schema validation should raise when required columns are missing."""
    df = pd.DataFrame({"claim_id": ["CLM001"]})
    with pytest.raises(ValueError, match="Missing required columns"):
        validate_schema(df)


def test_clean_claims_removes_duplicates(sample_claims: pd.DataFrame) -> None:
    """Cleaning should flag and remove duplicate claim_ids."""
    df = pd.concat([sample_claims, sample_claims.iloc[[0]]], ignore_index=True)
    cleaned = clean_claims(df)
    assert len(cleaned) == len(sample_claims)
    assert "is_duplicate" not in cleaned.columns or cleaned["claim_id"].is_unique


def test_provider_features(sample_claims: pd.DataFrame) -> None:
    """Provider features should be computed for each unique provider."""
    features = build_provider_features(sample_claims)
    assert len(features) == 2
    assert "avg_billed_per_claim" in features.columns
    assert "billed_to_allowed_ratio" in features.columns
    assert "weekend_claim_rate" in features.columns


def test_member_features(sample_claims: pd.DataFrame) -> None:
    """Member features should be computed for each unique member."""
    features = build_member_features(sample_claims)
    assert len(features) == 3
    assert "claims_per_month" in features.columns
    assert "unique_provider_count" in features.columns
    assert "pharmacy_to_medical_ratio" in features.columns


def test_fraud_score_range() -> None:
    """Combined fraud scores should fall within 0-100."""
    merged = pd.DataFrame(
        {
            "provider_id": ["P001", "P002"],
            "if_decision_score": [-0.2, 0.1],
            "if_flagged": [1, 0],
            "graph_centrality_score": [0.5, 0.1],
            "super_biller_flag": [1, 0],
            "unique_members_30d": [80, 10],
        }
    )
    scored = compute_fraud_score(merged)
    assert scored["fraud_score"].between(0, 100).all()
    assert set(scored["risk_level"]).issubset({"HIGH", "MEDIUM", "LOW"})
