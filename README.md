# Olist Revenue & Retention Analytics Platform

![CI](https://github.com/Kn1ght-10/olist-analytics-platform/actions/workflows/ci.yml/badge.svg)
![dbt](https://img.shields.io/badge/dbt-17_models_·_63_tests-FF694B?logo=dbt)
![DuckDB](https://img.shields.io/badge/DuckDB-warehouse-FFF000?logo=duckdb&logoColor=black)
![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)

**An end-to-end analytics engineering project**: raw e-commerce CSVs → tested dbt warehouse →
executive dashboard → decision memo with quantified recommendations. Built the way a real
analytics team ships: version-controlled SQL, data-quality gates in CI, and numbers that are
computed, never hand-typed.

```mermaid
flowchart LR
    A[8 raw CSV tables] -->|ingest/load_raw.py| B[(DuckDB raw schema)]
    B -->|dbt staging - 8 views| C[clean, typed, tested]
    C -->|dbt intermediate| D[int_orders_enriched]
    D -->|dbt marts - 8 tables| E[KPIs · cohorts · RFM · delivery impact]
    E --> F[Streamlit dashboard]
    E --> G[compute_insights.py → decision memo]
    H[GitHub Actions CI] -.->|dbt build + pytest on every push| C
```

## Why this project is built this way

| Decision | Reason |
|---|---|
| **dbt + DuckDB** | Same modeling discipline as Snowflake/BigQuery stacks, zero cloud cost, runs in CI in seconds |
| **63 schema/data tests + 3 singular tests** | The build fails if keys break, statuses drift, or deliveries precede purchases — tests caught a real bug during development |
| **Seeded sample-data generator** | CI needs no credentials; the generator preserves the real dataset's key signals (state skew, ~8% late deliveries, review scores correlated with lateness) |
| **`compute_insights.py`** | Every number in the memo is queried from the marts at build time — re-run after any refresh |
| **One person = `customer_unique_id`** | Olist's `customer_id` is order-scoped; retention math on it silently inflates churn. Handled in `dim_customers` |

## Quickstart (3 commands, ~60 seconds)

```bash
pip install -r requirements.txt
make all          # generate sample data → load DuckDB → dbt build (17 models, 66 tests) → insights → pytest
make dashboard    # Streamlit executive dashboard on localhost:8501
```

**Real data instead of sample:** `make real-data` (Kaggle credentials or HF mirror — see
`scripts/download_data.py`), then `make load build insights`. The pipeline is identical.

## Findings (from the 100K-order sample run — re-run `make insights` on real data)

| Finding | Number |
|---|---|
| Late deliveries → 1-star reviews | **6.9x** higher 1-star rate vs on-time (avg score 2.38 vs 4.28) |
| Delivered orders missing the estimate | 8.1% |
| Lifetime value at immediate churn risk (last order late + rated ≤2) | **R$ 701K** of R$ 15.0M |
| Revenue concentration | top decile of customers = **30.9%** of revenue |
| Champions/big-spender segments | 16.6% of customers → **29.5%** of revenue |

Full recommendations with owner-ready actions: [`reports/decision_memo.md`](reports/decision_memo.md)

## Warehouse layers

- **staging (8 views):** typed, renamed, deduplicated — e.g. `stg_order_reviews` resolves Olist's multiple-reviews-per-order quirk
- **intermediate:** `int_orders_enriched` — order grain + customer, payment, review, delivery-SLA fields
- **marts (8 tables):** `fct_orders`, `fct_order_items`, `dim_customers`, `mart_daily_kpis`, `mart_cohort_retention`, `mart_rfm_segments`, `mart_delivery_review_impact`, `mart_state_performance`

`dbt docs generate` gives the full lineage graph and column-level docs.

## Repo map

```
├── .github/workflows/ci.yml     # dbt build + pytest on every push
├── ingest/load_raw.py           # CSV → DuckDB raw schema with contract checks
├── dbt/                         # 17 models, 63 schema tests, 3 singular tests
├── scripts/
│   ├── generate_sample_data.py  # seeded, signal-preserving sample (CI default)
│   ├── download_data.py         # real Olist data (Kaggle / HF mirror)
│   └── compute_insights.py      # marts → insights.json + decision memo
├── app/dashboard.py             # Streamlit executive dashboard
├── analyses/                    # ad-hoc analysis SQL
├── docs/powerbi_guide.md        # connecting Power BI to the marts
└── tests/test_pipeline.py       # 8 pytest contracts on the generator/loader
```

## Data & license

Code: MIT. The real [Olist Brazilian E-Commerce dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
(~100K orders, 2016–2018) is **CC BY-NC-SA 4.0** by Olist — attribution required, non-commercial.
Sample data in CI is synthetic and license-free.

---
*Part of a 3-project portfolio: this analytics platform feeds a [churn & uplift model](../churn-uplift-system)
and grounds a [RAG support copilot](../support-copilot) via text-to-SQL over these marts.*
