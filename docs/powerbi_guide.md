# Connecting Power BI to the marts

Option A (simplest) - export marts to Parquet and import:
```sql
-- duckdb data/olist.duckdb
COPY main_marts.mart_daily_kpis TO 'exports/mart_daily_kpis.parquet' (FORMAT PARQUET);
-- repeat per mart, or use scripts below
```
Then Power BI Desktop -> Get Data -> Parquet.

Option B - live DuckDB connection via the official DuckDB ODBC driver
(duckdb.org/docs/api/odbc), then Get Data -> ODBC.

Suggested report pages mirroring the Streamlit app: Executive KPIs,
Cohort retention matrix (Matrix visual + conditional formatting),
RFM segments (bar + table), Delivery impact (clustered bar by bucket).
Define DAX measures for Revenue, AOV, and Late Rate rather than
pre-aggregating, so cross-filtering stays correct.
