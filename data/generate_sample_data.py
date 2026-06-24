"""Synthetic Medicare/Medicaid claims data generator with injected fraud patterns."""

from __future__ import annotations

import random
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker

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

ICD10_CODES = [
    "E11.9",
    "I10",
    "J06.9",
    "M54.5",
    "R51",
    "Z23",
    "F41.1",
    "K21.0",
    "N39.0",
    "G43.909",
]

CPT_CODES = [
    "99213",
    "99214",
    "99215",
    "36415",
    "80053",
    "93000",
    "71046",
    "96372",
    "90471",
    "99283",
]

PLACE_OF_SERVICE = ["11", "21", "22", "23", "02", "81"]
CLAIM_TYPES = ["inpatient", "outpatient", "pharmacy"]


def _random_claim_date(start: datetime, end: datetime) -> datetime:
    """Return a random datetime between start and end (inclusive)."""
    delta_days = (end - start).days
    return start + timedelta(days=random.randint(0, delta_days))


def _base_claim_amount(claim_type: str) -> tuple[float, float, float]:
    """Generate realistic billed, allowed, and paid amounts for a claim type."""
    if claim_type == "pharmacy":
        billed = round(random.uniform(25, 350), 2)
    elif claim_type == "inpatient":
        billed = round(random.uniform(1500, 12000), 2)
    else:
        billed = round(random.uniform(80, 2500), 2)

    allowed = round(billed * random.uniform(0.65, 0.95), 2)
    paid = round(allowed * random.uniform(0.85, 1.0), 2)
    return billed, allowed, paid


def _make_claim_row(
    claim_id: str,
    member_id: str,
    provider_id: str,
    claim_date: datetime,
    claim_type: str,
    billed_multiplier: float = 1.0,
    place_override: str | None = None,
) -> dict[str, object]:
    """Build a single claims record."""
    billed, allowed, paid = _base_claim_amount(claim_type)
    billed = round(billed * billed_multiplier, 2)
    allowed = round(allowed * billed_multiplier, 2)
    paid = round(paid * billed_multiplier, 2)

    return {
        "claim_id": claim_id,
        "member_id": member_id,
        "provider_id": provider_id,
        "claim_date": claim_date.strftime("%Y-%m-%d"),
        "diagnosis_code": random.choice(ICD10_CODES),
        "procedure_code": random.choice(CPT_CODES),
        "billed_amount": billed,
        "allowed_amount": allowed,
        "paid_amount": paid,
        "place_of_service": place_override or random.choice(PLACE_OF_SERVICE),
        "claim_type": claim_type,
    }


def generate_normal_claims(
    n_rows: int,
    faker: Faker,
    start_date: datetime,
    end_date: datetime,
    provider_pool: list[str],
    member_pool: list[str],
    claim_id_start: int = 1,
) -> list[dict[str, object]]:
    """Generate baseline legitimate-looking claims."""
    rows: list[dict[str, object]] = []
    for i in range(n_rows):
        claim_type = random.choices(
            CLAIM_TYPES, weights=[0.15, 0.65, 0.20], k=1
        )[0]
        rows.append(
            _make_claim_row(
                claim_id=f"CLM{claim_id_start + i:06d}",
                member_id=random.choice(member_pool),
                provider_id=random.choice(provider_pool),
                claim_date=_random_claim_date(start_date, end_date),
                claim_type=claim_type,
            )
        )
    return rows


def inject_fraud_patterns(
    rows: list[dict[str, object]],
    faker: Faker,
    start_date: datetime,
    end_date: datetime,
    n_fraud_rows: int = 500,
) -> list[dict[str, object]]:
    """Inject fraudulent billing patterns into the claims dataset."""
    fraud_rows: list[dict[str, object]] = []
    next_id = len(rows) + 1

    # Pattern 1: inflated billed amounts (3-5x normal)
    for i in range(int(n_fraud_rows * 0.4)):
        claim_type = random.choice(CLAIM_TYPES)
        fraud_rows.append(
            _make_claim_row(
                claim_id=f"CLM{next_id + i:06d}",
                member_id=f"M-FRAUD-{random.randint(1000, 1999)}",
                provider_id=f"P-FRAUD-INFLATE-{random.randint(1, 5)}",
                claim_date=_random_claim_date(start_date, end_date),
                claim_type=claim_type,
                billed_multiplier=random.uniform(3.0, 5.0),
            )
        )
    next_id += int(n_fraud_rows * 0.4)

    # Pattern 2: one provider billing 80+ unique members in 30 days
    super_biller = "P-FRAUD-SUPERBILLER"
    window_start = end_date - timedelta(days=30)
    super_members = [f"M-SB-{i:04d}" for i in range(85)]
    for i, member_id in enumerate(super_members):
        claim_date = window_start + timedelta(days=random.randint(0, 29))
        fraud_rows.append(
            _make_claim_row(
                claim_id=f"CLM{next_id + i:06d}",
                member_id=member_id,
                provider_id=super_biller,
                claim_date=claim_date,
                claim_type="outpatient",
                billed_multiplier=random.uniform(1.5, 2.5),
            )
        )
    next_id += len(super_members)

    # Pattern 3: doctor shopping — member visits 6+ providers in 30 days
    shopper_member = "M-FRAUD-SHOPPER"
    shopping_providers = [f"P-SHOP-{i:02d}" for i in range(7)]
    for i, provider_id in enumerate(shopping_providers):
        claim_date = window_start + timedelta(days=random.randint(0, 29))
        fraud_rows.append(
            _make_claim_row(
                claim_id=f"CLM{next_id + i:06d}",
                member_id=shopper_member,
                provider_id=provider_id,
                claim_date=claim_date,
                claim_type=random.choice(["outpatient", "pharmacy"]),
            )
        )
    next_id += len(shopping_providers)

    # Pattern 4: weekend claim spikes
    weekend_providers = [f"P-FRAUD-WEEKEND-{i}" for i in range(1, 4)]
    remaining = n_fraud_rows - len(fraud_rows)
    for i in range(max(0, remaining)):
        claim_date = _random_claim_date(start_date, end_date)
        while claim_date.weekday() < 5:
            claim_date = _random_claim_date(start_date, end_date)
        fraud_rows.append(
            _make_claim_row(
                claim_id=f"CLM{next_id + i:06d}",
                member_id=f"M-WKND-{random.randint(2000, 2999)}",
                provider_id=random.choice(weekend_providers),
                claim_date=claim_date,
                claim_type="outpatient",
                billed_multiplier=random.uniform(2.0, 4.0),
            )
        )

    # Label fraud rows for optional precision estimation
    for row in fraud_rows:
        row["is_fraud"] = 1

    for row in rows:
        row["is_fraud"] = 0

    return rows + fraud_rows


def generate_sample_data(
    output_path: Path | None = None,
    n_normal: int = 10_000,
    n_fraud: int = 500,
    random_seed: int = 42,
) -> Path:
    """Generate synthetic claims CSV and save to data/raw/claims.csv."""
    random.seed(random_seed)
    np.random.seed(random_seed)
    faker = Faker()
    Faker.seed(random_seed)

    if output_path is None:
        output_path = Path(__file__).resolve().parent / "raw" / "claims.csv"

    output_path.parent.mkdir(parents=True, exist_ok=True)

    start_date = datetime(2024, 1, 1)
    end_date = datetime(2024, 12, 31)

    provider_pool = [f"P{faker.unique.random_number(digits=5)}" for _ in range(200)]
    member_pool = [f"M{faker.unique.random_number(digits=5)}" for _ in range(1500)]

    print(f"[generate_sample_data] Generating {n_normal} normal claims...")
    normal_rows = generate_normal_claims(
        n_rows=n_normal,
        faker=faker,
        start_date=start_date,
        end_date=end_date,
        provider_pool=provider_pool,
        member_pool=member_pool,
    )

    print(f"[generate_sample_data] Injecting ~{n_fraud} fraudulent claims...")
    all_rows = inject_fraud_patterns(
        rows=normal_rows,
        faker=faker,
        start_date=start_date,
        end_date=end_date,
        n_fraud_rows=n_fraud,
    )

    df = pd.DataFrame(all_rows)
    df = df[REQUIRED_COLUMNS + ["is_fraud"]]
    df.to_csv(output_path, index=False)

    print(f"[generate_sample_data] Saved {len(df):,} rows to {output_path}")
    print(f"[generate_sample_data] Fraud rows: {df['is_fraud'].sum():,}")
    return output_path


if __name__ == "__main__":
    generate_sample_data()
