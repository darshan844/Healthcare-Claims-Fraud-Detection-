"""Combined fraud scoring pipeline."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


def get_project_root() -> Path:
    """Return the project root directory."""
    return Path(__file__).resolve().parents[2]


def _normalize_to_100(series: pd.Series, invert: bool = False) -> pd.Series:
    """Min-max normalize a series to 0-100 scale."""
    min_val = series.min()
    max_val = series.max()
    if max_val == min_val:
        normalized = pd.Series(50.0, index=series.index)
    else:
        normalized = (series - min_val) / (max_val - min_val) * 100.0

    if invert:
        normalized = 100.0 - normalized
    return normalized


def compute_fraud_score(merged_scores: pd.DataFrame) -> pd.DataFrame:
    """Combine IF and graph centrality into a final fraud score (0-100)."""
    print("[scorer] Computing combined fraud scores...")
    df = merged_scores.copy()

    # Lower IF decision score = more anomalous; invert for fraud direction
    df["normalized_if_score"] = _normalize_to_100(
        df["if_decision_score"], invert=True
    )
    df["normalized_centrality"] = _normalize_to_100(df["graph_centrality_score"])

    df["fraud_score"] = (
        0.6 * df["normalized_if_score"] + 0.4 * df["normalized_centrality"]
    ).round(2)

    # Boost score for graph cluster flags
    df.loc[df["super_biller_flag"] == 1, "fraud_score"] = np.minimum(
        100.0, df.loc[df["super_biller_flag"] == 1, "fraud_score"] + 15.0
    )

    df["risk_level"] = pd.cut(
        df["fraud_score"],
        bins=[-np.inf, 40, 70, np.inf],
        labels=["LOW", "MEDIUM", "HIGH"],
    ).astype(str)

    df["flagged_reason"] = df.apply(_build_flagged_reason, axis=1)
    print("[scorer] Fraud scores computed.")
    return df


def _build_flagged_reason(row: pd.Series) -> str:
    """Build human-readable flagged reason from model and graph signals."""
    reasons: list[str] = []
    if row.get("if_flagged", 0) == 1:
        reasons.append("Isolation Forest anomaly")
    if row.get("super_biller_flag", 0) == 1:
        members = int(row.get("unique_members_30d", 0))
        reasons.append(f"Super-biller: {members} members in 30 days")
    if row.get("graph_centrality_score", 0) > 0.1:
        reasons.append("High graph centrality")
    if not reasons:
        reasons.append("Within normal parameters")
    return "; ".join(reasons)


def build_fraud_results(
    scored: pd.DataFrame,
    provider_features: pd.DataFrame,
) -> pd.DataFrame:
    """Build final fraud results output table."""
    results = scored.merge(
        provider_features[["provider_id", "total_billed", "claim_count"]],
        on="provider_id",
        how="left",
    )
    output = results[
        [
            "provider_id",
            "fraud_score",
            "risk_level",
            "flagged_reason",
            "total_billed",
            "claim_count",
        ]
    ].sort_values("fraud_score", ascending=False)
    return output


def run_scoring(
    merged_scores_path: Path | None = None,
    provider_features_path: Path | None = None,
    output_path: Path | None = None,
) -> pd.DataFrame:
    """Run the combined scoring pipeline."""
    root = get_project_root()
    if merged_scores_path is None:
        merged_scores_path = root / "data" / "processed" / "graph_merged_scores.csv"
    if provider_features_path is None:
        provider_features_path = root / "data" / "processed" / "provider_features.csv"
    if output_path is None:
        output_path = root / "data" / "processed" / "fraud_results.csv"

    print("[scorer] Starting combined scoring pipeline...")
    merged_scores = pd.read_csv(merged_scores_path)
    provider_features = pd.read_csv(provider_features_path)

    scored = compute_fraud_score(merged_scores)
    results = build_fraud_results(scored, provider_features)

    output_path.parent.mkdir(parents=True, exist_ok=True)
    results.to_csv(output_path, index=False)

    high = (results["risk_level"] == "HIGH").sum()
    medium = (results["risk_level"] == "MEDIUM").sum()
    low = (results["risk_level"] == "LOW").sum()
    print(f"[scorer] HIGH: {high}, MEDIUM: {medium}, LOW: {low}")
    print(f"[scorer] Results saved to {output_path}")
    print("[scorer] Scoring complete.")
    return results


if __name__ == "__main__":
    run_scoring()
