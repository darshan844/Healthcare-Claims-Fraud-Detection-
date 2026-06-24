"""Feature engineering for provider and member fraud signals."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def get_project_root() -> Path:
    """Return the project root directory."""
    return Path(__file__).resolve().parents[2]


def _weeks_in_range(dates: pd.Series) -> float:
    """Compute span of dates in weeks (minimum 1 week)."""
    if dates.empty:
        return 1.0
    span_days = (dates.max() - dates.min()).days
    return max(span_days / 7.0, 1.0)


def _months_in_range(dates: pd.Series) -> float:
    """Compute span of dates in months (minimum 1 month)."""
    if dates.empty:
        return 1.0
    span_days = (dates.max() - dates.min()).days
    return max(span_days / 30.0, 1.0)


def build_provider_features(claims: pd.DataFrame) -> pd.DataFrame:
    """Build provider-level fraud detection features."""
    print("[features] Building provider-level features...")
    df = claims.copy()
    df["is_weekend"] = df["claim_date"].dt.dayofweek >= 5
    df["is_high_value"] = df["billed_amount"] > 5000

    grouped = df.groupby("provider_id")
    features = grouped.agg(
        avg_billed_per_claim=("billed_amount", "mean"),
        total_billed=("billed_amount", "sum"),
        claim_count=("claim_id", "count"),
        unique_member_count=("member_id", "nunique"),
        unique_diagnosis_count=("diagnosis_code", "nunique"),
        high_value_claim_rate=("is_high_value", "mean"),
        weekend_claim_rate=("is_weekend", "mean"),
        min_claim_date=("claim_date", "min"),
        max_claim_date=("claim_date", "max"),
        total_allowed=("allowed_amount", "sum"),
    ).reset_index()

    # billed_to_allowed_ratio
    features["billed_to_allowed_ratio"] = np.where(
        features["total_allowed"] > 0,
        features["total_billed"] / features["total_allowed"],
        1.0,
    )

    # claim_frequency_per_week
    weeks = features.apply(
        lambda row: _weeks_in_range(
            df.loc[df["provider_id"] == row["provider_id"], "claim_date"]
        ),
        axis=1,
    )
    features["claim_frequency_per_week"] = features["claim_count"] / weeks

    features = features.drop(columns=["min_claim_date", "max_claim_date", "total_allowed"])
    print(f"[features] Provider features: {len(features):,} providers.")
    return features


def build_member_features(claims: pd.DataFrame) -> pd.DataFrame:
    """Build member-level fraud detection features."""
    print("[features] Building member-level features...")
    df = claims.copy()
    df["is_er"] = df["place_of_service"].isin(["23", "81"]) | (
        df["procedure_code"] == "99283"
    )
    df["is_pharmacy"] = df["claim_type"] == "pharmacy"
    df["is_medical"] = df["claim_type"].isin(["inpatient", "outpatient"])

    grouped = df.groupby("member_id")
    features = grouped.agg(
        claim_count=("claim_id", "count"),
        avg_paid_amount=("paid_amount", "mean"),
        unique_provider_count=("provider_id", "nunique"),
        er_visit_count=("is_er", "sum"),
        pharmacy_count=("is_pharmacy", "sum"),
        medical_count=("is_medical", "sum"),
        min_claim_date=("claim_date", "min"),
        max_claim_date=("claim_date", "max"),
    ).reset_index()

    months = features.apply(
        lambda row: _months_in_range(
            df.loc[df["member_id"] == row["member_id"], "claim_date"]
        ),
        axis=1,
    )
    features["claims_per_month"] = features["claim_count"] / months
    features["er_visit_frequency"] = features["er_visit_count"] / months

    features["pharmacy_to_medical_ratio"] = np.where(
        features["medical_count"] > 0,
        features["pharmacy_count"] / features["medical_count"],
        features["pharmacy_count"].astype(float),
    )

    features = features.drop(
        columns=[
            "min_claim_date",
            "max_claim_date",
            "er_visit_count",
            "pharmacy_count",
            "medical_count",
        ]
    )
    print(f"[features] Member features: {len(features):,} members.")
    return features


def run_feature_engineering(
    claims_path: Path | None = None,
    provider_output: Path | None = None,
    member_output: Path | None = None,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run feature engineering and save outputs."""
    root = get_project_root()
    if claims_path is None:
        claims_path = root / "data" / "processed" / "claims_clean.csv"
    if provider_output is None:
        provider_output = root / "data" / "processed" / "provider_features.csv"
    if member_output is None:
        member_output = root / "data" / "processed" / "member_features.csv"

    print("[features] Starting feature engineering...")
    claims = pd.read_csv(claims_path, parse_dates=["claim_date"])

    provider_features = build_provider_features(claims)
    member_features = build_member_features(claims)

    provider_output.parent.mkdir(parents=True, exist_ok=True)
    provider_features.to_csv(provider_output, index=False)
    member_features.to_csv(member_output, index=False)

    print(f"[features] Saved provider features to {provider_output}")
    print(f"[features] Saved member features to {member_output}")
    print("[features] Feature engineering complete.")
    return provider_features, member_features


if __name__ == "__main__":
    run_feature_engineering()
