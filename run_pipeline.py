"""End-to-end fraud detection pipeline runner."""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure project root is on sys.path
PROJECT_ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.features.engineer import run_feature_engineering
from src.ingestion.pipeline import run_ingestion
from src.models.graph_analysis import run_graph_analysis
from src.models.isolation_forest import run_isolation_forest
from src.reporting.report import run_reporting
from src.scoring.scorer import run_scoring


def run_full_pipeline() -> None:
    """Execute all pipeline steps in sequence."""
    print("=" * 70)
    print("HEALTHCARE CLAIMS FRAUD DETECTION — FULL PIPELINE")
    print("=" * 70)

    run_ingestion()
    run_feature_engineering()
    run_isolation_forest()
    run_graph_analysis()
    run_scoring()
    run_reporting()

    print("=" * 70)
    print("PIPELINE COMPLETE")
    print("=" * 70)


if __name__ == "__main__":
    run_full_pipeline()
