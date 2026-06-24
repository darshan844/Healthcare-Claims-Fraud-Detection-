"""FastAPI REST endpoint for provider fraud scoring."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FRAUD_RESULTS_PATH = PROJECT_ROOT / "data" / "processed" / "fraud_results.csv"
CLAIMS_PATH = PROJECT_ROOT / "data" / "processed" / "claims_clean.csv"
RAW_CLAIMS_PATH = PROJECT_ROOT / "data" / "raw" / "claims.csv"
IF_SCORES_PATH = PROJECT_ROOT / "data" / "processed" / "if_scores.csv"
MODEL_PATH = PROJECT_ROOT / "data" / "processed" / "isolation_forest_model.joblib"
SCALER_PATH = PROJECT_ROOT / "data" / "processed" / "isolation_forest_scaler.joblib"

app = FastAPI(
    title="Healthcare Claims Fraud Detection API",
    description="Score providers for fraud risk based on claims analysis.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

fraud_results: pd.DataFrame | None = None
model: IsolationForest | None = None
scaler: StandardScaler | None = None


class ProviderScoreRequest(BaseModel):
    """Request body for provider scoring."""

    provider_id: str


class ProviderScoreResponse(BaseModel):
    """Response body for provider scoring."""

    provider_id: str
    fraud_score: float
    risk_level: str
    flagged_reason: str
    total_billed: float
    claim_count: int


@app.on_event("startup")
def load_artifacts() -> None:
    """Load model and fraud results on application startup."""
    global fraud_results, model, scaler

    if MODEL_PATH.exists() and SCALER_PATH.exists():
        model = joblib.load(MODEL_PATH)
        scaler = joblib.load(SCALER_PATH)
        print(f"[api] Loaded Isolation Forest model from {MODEL_PATH}")
    else:
        print(f"[api] Warning: model artifacts not found at {MODEL_PATH}")

    if not FRAUD_RESULTS_PATH.exists():
        print(f"[api] Warning: fraud results not found at {FRAUD_RESULTS_PATH}")
        fraud_results = pd.DataFrame()
        return

    fraud_results = pd.read_csv(FRAUD_RESULTS_PATH)
    print(f"[api] Loaded {len(fraud_results):,} provider scores from disk.")


@app.get("/")
def root() -> dict[str, object]:
    """Root endpoint with API usage information."""
    provider_count = 0 if fraud_results is None else len(fraud_results)
    return {
        "service": "Healthcare Claims Fraud Detection API",
        "status": "running",
        "providers_loaded": provider_count,
        "endpoints": {
            "health": "GET /health",
            "score_provider": "POST /score-provider",
            "dashboard_summary": "GET /dashboard/summary",
            "dashboard_providers": "GET /dashboard/providers",
            "dashboard_top_fraud": "GET /dashboard/top-fraud",
            "interactive_docs": "GET /docs",
        },
        "example_request": {
            "method": "POST",
            "url": "/score-provider",
            "body": {"provider_id": "P-FRAUD-SUPERBILLER"},
        },
    }


@app.get("/health")
def health_check() -> dict[str, str]:
    """Health check endpoint."""
    return {"status": "ok"}


@app.post("/score-provider", response_model=ProviderScoreResponse)
def score_provider(request: ProviderScoreRequest) -> dict[str, Any]:
    """Return fraud score and risk level for a given provider."""
    if fraud_results is None or fraud_results.empty:
        raise HTTPException(
            status_code=503,
            detail="Fraud results not loaded. Run the pipeline first.",
        )

    match = fraud_results[fraud_results["provider_id"] == request.provider_id]
    if match.empty:
        raise HTTPException(
            status_code=404,
            detail=f"Provider '{request.provider_id}' not found.",
        )

    row = match.iloc[0]
    return {
        "provider_id": row["provider_id"],
        "fraud_score": float(row["fraud_score"]),
        "risk_level": row["risk_level"],
        "flagged_reason": row["flagged_reason"],
        "total_billed": float(row["total_billed"]),
        "claim_count": int(row["claim_count"]),
    }


def _require_fraud_results() -> pd.DataFrame:
    """Return loaded fraud results or raise 503."""
    if fraud_results is None or fraud_results.empty:
        raise HTTPException(
            status_code=503,
            detail="Fraud results not loaded. Run the pipeline first.",
        )
    return fraud_results


def _compute_model_precision(results: pd.DataFrame) -> float:
    """Estimate model precision using known fraud labels when available."""
    claims_path = RAW_CLAIMS_PATH if RAW_CLAIMS_PATH.exists() else CLAIMS_PATH
    if not claims_path.exists():
        return 0.0

    claims = pd.read_csv(claims_path)
    if "is_fraud" not in claims.columns:
        return 0.0

    fraud_providers = set(
        claims.loc[claims["is_fraud"] == 1, "provider_id"].unique()
    )
    if not fraud_providers:
        return 0.0

    flagged = results[results["risk_level"].isin(["HIGH", "MEDIUM"])]
    if flagged.empty:
        return 0.0

    true_positives = flagged["provider_id"].isin(fraud_providers).sum()
    return round(100.0 * true_positives / len(flagged), 2)


def _compute_fraud_detection_rate() -> float:
    """Compute fraud detection rate from Isolation Forest scores."""
    if IF_SCORES_PATH.exists():
        if_scores = pd.read_csv(IF_SCORES_PATH)
        if "if_flagged" in if_scores.columns and len(if_scores) > 0:
            return round(100.0 * if_scores["if_flagged"].sum() / len(if_scores), 2)
    return 0.0


def _get_total_claims() -> int:
    """Return total claims count from processed or raw claims file."""
    if CLAIMS_PATH.exists():
        return len(pd.read_csv(CLAIMS_PATH))
    if RAW_CLAIMS_PATH.exists():
        return len(pd.read_csv(RAW_CLAIMS_PATH))
    return 0


@app.get("/dashboard/summary")
def dashboard_summary() -> dict[str, float | int]:
    """Return aggregate dashboard KPI metrics."""
    results = _require_fraud_results()
    at_risk = results[results["risk_level"].isin(["HIGH", "MEDIUM"])]

    return {
        "total_providers": len(results),
        "total_claims": _get_total_claims(),
        "total_billed_at_risk": round(float(at_risk["total_billed"].sum()), 2),
        "high_risk_count": int((results["risk_level"] == "HIGH").sum()),
        "medium_risk_count": int((results["risk_level"] == "MEDIUM").sum()),
        "low_risk_count": int((results["risk_level"] == "LOW").sum()),
        "fraud_detection_rate": _compute_fraud_detection_rate(),
        "model_precision": _compute_model_precision(results),
    }


@app.get("/dashboard/providers")
def dashboard_providers(
    risk_level: Literal["HIGH", "MEDIUM", "LOW", "ALL"] = Query("ALL"),
    sort_by: Literal["fraud_score", "total_billed", "claim_count"] = Query(
        "fraud_score"
    ),
    limit: int = Query(50, ge=1, le=500),
) -> list[dict[str, Any]]:
    """Return filtered and sorted provider fraud results."""
    results = _require_fraud_results().copy()

    if risk_level != "ALL":
        results = results[results["risk_level"] == risk_level]

    results = results.sort_values(sort_by, ascending=False).head(limit)

    return [
        {
            "provider_id": row["provider_id"],
            "fraud_score": float(row["fraud_score"]),
            "risk_level": row["risk_level"],
            "flagged_reason": row["flagged_reason"],
            "total_billed": float(row["total_billed"]),
            "claim_count": int(row["claim_count"]),
        }
        for _, row in results.iterrows()
    ]


@app.get("/dashboard/top-fraud")
def dashboard_top_fraud(
    limit: int = Query(10, ge=1, le=100),
) -> list[dict[str, Any]]:
    """Return top providers by fraud score."""
    results = _require_fraud_results().sort_values("fraud_score", ascending=False)
    top = results.head(limit)

    return [
        {
            "provider_id": row["provider_id"],
            "fraud_score": float(row["fraud_score"]),
            "risk_level": row["risk_level"],
            "flagged_reason": row["flagged_reason"],
            "total_billed": float(row["total_billed"]),
            "claim_count": int(row["claim_count"]),
        }
        for _, row in top.iterrows()
    ]
