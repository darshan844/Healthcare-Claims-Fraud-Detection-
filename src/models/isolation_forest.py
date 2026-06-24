"""Isolation Forest anomaly detection for provider fraud."""

from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

FEATURE_COLUMNS = [
    "avg_billed_per_claim",
    "billed_to_allowed_ratio",
    "claim_frequency_per_week",
    "unique_member_count",
    "unique_diagnosis_count",
    "high_value_claim_rate",
    "weekend_claim_rate",
]


def get_project_root() -> Path:
    """Return the project root directory."""
    return Path(__file__).resolve().parents[2]


def train_isolation_forest(
    provider_features: pd.DataFrame,
    contamination: float = 0.05,
    n_estimators: int = 200,
    random_state: int = 42,
) -> tuple[IsolationForest, StandardScaler, pd.DataFrame]:
    """Train Isolation Forest on provider features and return scores."""
    print("[isolation_forest] Training Isolation Forest model...")
    X = provider_features[FEATURE_COLUMNS].fillna(0.0).values

    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = IsolationForest(
        contamination=contamination,
        n_estimators=n_estimators,
        random_state=random_state,
    )
    model.fit(X_scaled)

    predictions = model.predict(X_scaled)
    decision_scores = model.decision_function(X_scaled)

    results = provider_features[["provider_id"]].copy()
    results["if_prediction"] = predictions
    results["if_decision_score"] = decision_scores
    results["if_flagged"] = (predictions == -1).astype(int)

    total_flagged = results["if_flagged"].sum()
    fraud_rate = 100.0 * total_flagged / len(results)
    print(f"[isolation_forest] Total flagged providers: {total_flagged}")
    print(f"[isolation_forest] Fraud rate: {fraud_rate:.2f}%")

    return model, scaler, results


def save_model(
    model: IsolationForest,
    scaler: StandardScaler,
    model_path: Path,
    scaler_path: Path,
) -> None:
    """Persist trained model and scaler with joblib."""
    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_path)
    joblib.dump(scaler, scaler_path)
    print(f"[isolation_forest] Model saved to {model_path}")
    print(f"[isolation_forest] Scaler saved to {scaler_path}")


def load_model(
    model_path: Path,
    scaler_path: Path,
) -> tuple[IsolationForest, StandardScaler]:
    """Load trained model and scaler from disk."""
    return joblib.load(model_path), joblib.load(scaler_path)


def run_isolation_forest(
    provider_features_path: Path | None = None,
    model_path: Path | None = None,
    scaler_path: Path | None = None,
    scores_output: Path | None = None,
) -> pd.DataFrame:
    """Train model, save artifacts, and write provider IF scores."""
    root = get_project_root()
    if provider_features_path is None:
        provider_features_path = root / "data" / "processed" / "provider_features.csv"
    if model_path is None:
        model_path = root / "data" / "processed" / "isolation_forest_model.joblib"
    if scaler_path is None:
        scaler_path = root / "data" / "processed" / "isolation_forest_scaler.joblib"
    if scores_output is None:
        scores_output = root / "data" / "processed" / "if_scores.csv"

    provider_features = pd.read_csv(provider_features_path)
    model, scaler, results = train_isolation_forest(provider_features)
    save_model(model, scaler, model_path, scaler_path)

    scores_output.parent.mkdir(parents=True, exist_ok=True)
    results.to_csv(scores_output, index=False)
    print(f"[isolation_forest] Scores saved to {scores_output}")
    return results


if __name__ == "__main__":
    run_isolation_forest()
