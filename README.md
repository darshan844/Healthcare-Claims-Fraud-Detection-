# Healthcare Claims Fraud Detection

Detect fraudulent billing patterns across provider-member networks using **anomaly detection** (Isolation Forest) and **graph-based analysis** (NetworkX) on Medicare/Medicaid claims data.

## Project Structure

```
├── data/
│   ├── raw/                  # raw claims CSVs
│   ├── processed/            # cleaned, feature-engineered data
│   └── generate_sample_data.py
├── src/
│   ├── ingestion/pipeline.py
│   ├── features/engineer.py
│   ├── models/
│   │   ├── isolation_forest.py
│   │   └── graph_analysis.py
│   ├── scoring/scorer.py
│   └── reporting/report.py
├── api/main.py
├── frontend/                 # React dashboard (Vite + Tailwind + Recharts)
├── notebooks/eda.ipynb
├── tests/test_pipeline.py
├── run_pipeline.py
├── Dockerfile
└── requirements.txt
```

## Setup

Run each command on its own line:

```bash
# Navigate to the project directory
cd "/Users/chaitralikadam/Movies/Health Fraud Detection"

# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Generate Sample Data

```bash
python data/generate_sample_data.py
```

## Run the Pipeline

```bash
python run_pipeline.py
```

## Run the API

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

Open in browser:
- **http://localhost:8000/** — API info
- **http://localhost:8000/docs** — interactive Swagger UI
- **http://localhost:8000/health** — health check

### Endpoints

**Health check**
```bash
curl http://localhost:8000/health
# {"status":"ok"}
```

**Score a provider**
```bash
curl -X POST http://localhost:8000/score-provider \
  -H "Content-Type: application/json" \
  -d '{"provider_id": "P-FRAUD-SUPERBILLER"}'
```

Sample response:
```json
{
  "provider_id": "P-FRAUD-SUPERBILLER",
  "fraud_score": 87.5,
  "risk_level": "HIGH",
  "flagged_reason": "Isolation Forest anomaly; Super-biller: 85 members in 30 days; High graph centrality"
}
```

Interactive docs: http://localhost:8000/docs

## Frontend

Run the React dashboard (requires the API to be running):

```bash
cd frontend
npm install
npm run dev
```

Opens at **http://localhost:5173**

Run backend in parallel (separate terminal):

```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

### Dashboard Features

- **KPI summary cards** — total claims, high-risk providers, billed at risk, model precision
- **Risk donut chart** — HIGH / MEDIUM / LOW distribution
- **Top 10 bar chart** — highest fraud-score providers
- **Live score lookup** — search any provider ID
- **Provider table** — filter, sort, search, and paginate all providers

### Dashboard API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /dashboard/summary` | Aggregate KPI metrics |
| `GET /dashboard/providers` | Filtered/sorted provider list |
| `GET /dashboard/top-fraud` | Top N highest-risk providers |

## Docker

```bash
# Build image
docker build -t healthcare-fraud-detection .

# Run container (mount data volume if needed)
docker run -p 8000:8000 healthcare-fraud-detection
```

> **Note:** Generate data and run the pipeline before starting the container, or bake artifacts into the image.

## Run Tests

```bash
pytest tests/ -v
```

## Sample Pipeline Output

```
[isolation_forest] Total flagged providers: 10
[isolation_forest] Fraud rate: 5.00%
[graph_analysis] Super-biller providers flagged: 1
[scorer] HIGH: 8, MEDIUM: 12, LOW: 185
```

Fraud results (`fraud_results.csv`):

| provider_id | fraud_score | risk_level | flagged_reason | total_billed | claim_count |
|-------------|-------------|------------|----------------|--------------|-------------|
| P-FRAUD-SUPERBILLER | 92.3 | HIGH | Super-biller: 85 members in 30 days | 125,430.00 | 85 |
| P-FRAUD-INFLATE-1 | 78.1 | HIGH | Isolation Forest anomaly | 45,200.00 | 42 |

## Scoring Formula

```
fraud_score = (0.6 × normalized_IF_score) + (0.4 × normalized_centrality)
```

Risk levels:
- **HIGH** — score ≥ 70
- **MEDIUM** — score 40–69
- **LOW** — score < 40

## License

MIT
