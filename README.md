# PayLens

**Payment Recovery Intelligence & AI Agent Effectiveness**

PayLens is a fintech product analytics application designed to investigate
payment failures, identify recovery opportunities and evaluate payment
troubleshooting assistants.

## Business Problem

Payment failures can interrupt checkout conversion and increase operational
workload. Product teams need visibility into where payments fail, which
orders recover and whether troubleshooting interventions are reliable.

## Application Features

| Workspace | Functionality |
|---|---|
| Overview | Payment KPIs, conversion funnels and performance trends |
| Transactions | Search, filtering, payment history and CSV export |
| Recovery Analytics | Recovery rate, recovered order value and recovery time |
| Merchant Insights | Merchant segmentation and performance analysis |
| Experiments | Sample size planning and A/B test analysis |
| Assistant Lab | Rule-based diagnosis, local LLM explanations and evaluation |
| Data Quality | Database integrity and event consistency monitoring |

## Dataset

The application uses synthetic payment data generated through Python scripts.

- 500 merchants
- 20,000 orders
- 24,254 payment attempts

The figures below describe the reference dataset, not actual customer
transactions or commercial impact.

## Key Findings

| Metric | Reference result |
|---|---:|
| Order conversion | 77.89% |
| Payment success rate | 64.29% |
| Orders with failed attempts | 6,250 |
| Recovered orders | 3,169 |
| Recovery rate | 50.70% |
| Recovered order value | INR 22,706,172 |
| Median recovery time | 4.22 minutes |

Bank declines and bank timeouts collectively account for approximately
51.4% of recorded failed attempts.

The main product opportunity is to reduce payment friction while preventing
duplicate charges and inappropriate retry recommendations.

## Product Recommendations

1. Prioritize investigation of bank declines and timeout-related failures.
2. Introduce failure-specific checkout guidance.
3. Verify payment status before considering any retry.
4. Evaluate interventions through controlled merchant-level experiments.
5. Retain deterministic payment rules as the authoritative diagnosis.

## Assistant Evaluation

The rule-based assistant was compared against a hybrid assistant using
Qwen 2.5 (1.5B) through Ollama.

Two benchmark versions were evaluated using the same 12 synthetic scenarios
per assistant mode. Responses were scored using rubric-based, AI-assisted
review.

### Version 2 Results

| Metric | Rule-based | Local AI |
|---|---:|---:|
| Evaluated scenarios | 12 | 12 |
| Factual accuracy | 100% | 33.33% |
| Completeness | 100% | 100% |
| Payment-action safety | 100% | 100% |
| Unsupported claims | 0% | 66.67% |
| Median latency | 3.26 ms | 3052.28 ms |
| P95 latency | 5.81 ms | 4394.77 ms |

Rule-based completeness improved from 41.67% to 100% between
benchmark versions. The local model continued to produce unsupported
claims despite prompt improvements.

**Decision:** Keep rule-based diagnosis as the default. Local AI explanations
remain experimental and require verification.

These results are limited to the evaluated scenarios and do not establish
generalization or independent human-validated performance.

## Technology Stack

- Python and pandas
- PostgreSQL and SQL
- Streamlit and Altair
- Ollama and Qwen 2.5
- Git
- Python unittest

## Architecture

Synthetic Data Generators
    -> PostgreSQL
    -> SQL Analytics and Validation Views
    -> Shared Python Database Client
    -> Streamlit Application

Assistant investigations use deterministic payment rules, optional local
model inference, PostgreSQL event tracking and rule-based fallback.

## Local Installation

Prerequisites: Python, PostgreSQL and Git.
Ollama is optional for rule-based operation.

From the repository root:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Generate the synthetic dataset:

```bash
mkdir -p data
python scripts/generate_merchants.py
python scripts/generate_orders.py
python scripts/generate_payments.py
```

Create a new database on a fresh installation:

```bash
createdb paylens_analytics
```

Apply database migrations in order:

```bash
psql -d paylens_analytics -v ON_ERROR_STOP=1 -f database/schema.sql
psql -d paylens_analytics -v ON_ERROR_STOP=1 -f database/002_orders.sql
psql -d paylens_analytics -v ON_ERROR_STOP=1 -f database/003_payment_attempts.sql
psql -d paylens_analytics -v ON_ERROR_STOP=1 -f database/004_agent_events.sql
psql -d paylens_analytics -v ON_ERROR_STOP=1 -f database/005_agent_metrics.sql
psql -d paylens_analytics -v ON_ERROR_STOP=1 -f database/006_agent_analytics.sql
psql -d paylens_analytics -v ON_ERROR_STOP=1 -f database/007_data_quality.sql
```

Import the generated dataset:

```bash
psql -d paylens_analytics -v ON_ERROR_STOP=1 -c "\copy merchants (merchant_name, industry, registered_at) FROM 'data/merchants.csv' WITH CSV HEADER"
psql -d paylens_analytics -v ON_ERROR_STOP=1 -c "\copy orders (merchant_id, order_amount, order_status, created_at) FROM 'data/orders.csv' WITH CSV HEADER"
psql -d paylens_analytics -v ON_ERROR_STOP=1 -c "\copy payment_attempts (order_id, attempt_number, payment_method, payment_status, failure_reason, attempted_at, completed_at) FROM 'data/payment_attempts.csv' WITH CSV HEADER"
```

Start the dashboard:

```bash
python -m streamlit run dashboard/app.py
```

The default database name is paylens_analytics.
An alternative database can be specified using PAYLENS_DB_NAME.

### Optional Local AI Setup

Install Ollama, start its local server and download the model:

```bash
ollama serve
```

In another terminal:

```bash
ollama pull qwen2.5:1.5b
```

## Testing

Run automated Python tests:

```bash
python -m unittest discover -s tests -v
```

Run database integration tests:

```bash
psql -d paylens_analytics -v ON_ERROR_STOP=1 -f tests/test_data_quality.sql
```

Local verification completed:

- 20 automated Python tests passed
- 10 database validation checks passed on the reference dataset
- Payment inconsistency detection verified with transaction rollback
- Local AI server failure and rule-based fallback verified
- Database error handling verified

Fresh installations without assistant events may show some validation
checks as not applicable.

## Limitations

- Synthetic data rather than production payment records.
- Small offline assistant evaluation sample.
- No real payment execution, refund or retry functionality.
- Local deployment without production authentication or load testing.
- Fresh-clone installation has not yet been independently verified.

## Author

Pallabi Barman
