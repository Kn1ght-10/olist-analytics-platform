.PHONY: setup sample-data real-data load build insights dashboard test all clean

setup:
	pip install -r requirements.txt

## Generate seeded synthetic sample data (CI + local dev without Kaggle account)
sample-data:
	python scripts/generate_sample_data.py --orders 100000 --out data/raw

## Download the real Olist dataset (requires Kaggle credentials OR internet access to HF)
real-data:
	python scripts/download_data.py --out data/raw

load:
	python ingest/load_raw.py --raw-dir data/raw --db data/olist.duckdb

build:
	cd dbt && dbt build --profiles-dir .

insights:
	python scripts/compute_insights.py --db data/olist.duckdb

dashboard:
	streamlit run app/dashboard.py

test:
	pytest tests/ -v

all: sample-data load build insights test
