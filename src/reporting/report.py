"""Fraud summary report generator."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


def get_project_root() -> Path:
    """Return the project root directory."""
    return Path(__file__).resolve().parents[2]


def _estimate_precision(
    fraud_results: pd.DataFrame,
    claims_path: Path,
) -> str:
    """Estimate model precision using known fraud labels if available."""
    if not claims_path.exists():
        return "N/A (no labeled data available)"

    claims = pd.read_csv(claims_path)
    if "is_fraud" not in claims.columns:
        return "N/A (no labeled data available)"

    # Map fraud labels to providers via claims
    fraud_providers = set(
        claims.loc[claims["is_fraud"] == 1, "provider_id"].unique()
    )
    if not fraud_providers:
        return "N/A (no fraud labels in data)"

    flagged = fraud_results[fraud_results["risk_level"].isin(["HIGH", "MEDIUM"])]
    if flagged.empty:
        return "0.00%"

    true_positives = flagged["provider_id"].isin(fraud_providers).sum()
    precision = 100.0 * true_positives / len(flagged)
    return f"{precision:.2f}%"


def generate_report(
    fraud_results: pd.DataFrame,
    claims_path: Path,
    output_path: Path,
) -> Path:
    """Generate a text summary report of fraud detection results."""
    print("[report] Generating fraud summary report...")
    claims = pd.read_csv(claims_path, parse_dates=["claim_date"])

    total_claims = len(claims)
    total_providers = len(fraud_results)
    high_count = (fraud_results["risk_level"] == "HIGH").sum()
    medium_count = (fraud_results["risk_level"] == "MEDIUM").sum()
    low_count = (fraud_results["risk_level"] == "LOW").sum()

    at_risk = fraud_results[fraud_results["risk_level"].isin(["HIGH", "MEDIUM"])]
    total_billed_at_risk = at_risk["total_billed"].sum()

    top_10 = fraud_results.head(10)
    precision = _estimate_precision(fraud_results, claims_path)

    lines: list[str] = [
        "=" * 70,
        "HEALTHCARE CLAIMS FRAUD DETECTION — SUMMARY REPORT",
        "=" * 70,
        "",
        f"Total claims processed:        {total_claims:>10,}",
        f"Total providers analyzed:      {total_providers:>10,}",
        "",
        "Risk Level Distribution:",
        f"  HIGH risk providers:         {high_count:>10,}",
        f"  MEDIUM risk providers:       {medium_count:>10,}",
        f"  LOW risk providers:          {low_count:>10,}",
        "",
        f"Total billed amount at risk:   ${total_billed_at_risk:>14,.2f}",
        f"Model precision estimate:      {precision:>14}",
        "",
        "-" * 70,
        "TOP 10 HIGHEST-RISK PROVIDERS",
        "-" * 70,
        f"{'Provider ID':<20} {'Score':>8} {'Risk':>8} {'Billed':>14} {'Claims':>8}",
        "-" * 70,
    ]

    for _, row in top_10.iterrows():
        lines.append(
            f"{row['provider_id']:<20} "
            f"{row['fraud_score']:>8.1f} "
            f"{row['risk_level']:>8} "
            f"${row['total_billed']:>13,.2f} "
            f"{int(row['claim_count']):>8}"
        )

    lines.extend(["", "=" * 70, "END OF REPORT", "=" * 70])

    output_path.parent.mkdir(parents=True, exist_ok=True)
    report_text = "\n".join(lines)
    output_path.write_text(report_text)

    print(f"[report] Report saved to {output_path}")
    print(report_text)
    return output_path


def run_reporting(
    fraud_results_path: Path | None = None,
    claims_path: Path | None = None,
    output_path: Path | None = None,
) -> Path:
    """Run the reporting pipeline."""
    root = get_project_root()
    if fraud_results_path is None:
        fraud_results_path = root / "data" / "processed" / "fraud_results.csv"
    if claims_path is None:
        claims_path = root / "data" / "raw" / "claims.csv"
    if output_path is None:
        output_path = root / "data" / "processed" / "fraud_summary_report.txt"

    fraud_results = pd.read_csv(fraud_results_path)
    return generate_report(fraud_results, claims_path, output_path)


if __name__ == "__main__":
    run_reporting()
