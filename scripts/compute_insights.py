"""Query the marts and write reports/insights.json + reports/decision_memo.md.

Run after `make build`. Re-run any time the data changes - the memo numbers
always reflect the database, never hand-typed values.
"""
import argparse
import json
import duckdb

def q1(con, sql):
    return con.execute(sql).fetchone()[0]

def compute(db_path: str) -> dict:
    con = duckdb.connect(db_path, read_only=True)
    m = "main_marts"
    i = {}
    i["orders"] = q1(con, f"select count(*) from {m}.fct_orders")
    i["customers"] = q1(con, f"select count(*) from {m}.dim_customers")
    i["states"] = q1(con, f"select count(*) from {m}.mart_state_performance")
    i["revenue"] = round(q1(con, f"select sum(revenue) from {m}.mart_daily_kpis"), 2)
    i["aov"] = round(q1(con, f"select sum(revenue)/sum(orders) from {m}.mart_daily_kpis"), 2)
    i["late_rate"] = round(q1(con, f"""
        select avg(case when is_late then 1.0 else 0.0 end)
        from {m}.fct_orders where order_status='delivered'"""), 4)

    row = con.execute(f"""
        select
            max(case when delivery_bucket='late' then one_star_rate end),
            max(case when delivery_bucket='on_time' then one_star_rate end),
            max(case when delivery_bucket='late' then avg_review_score end),
            max(case when delivery_bucket='on_time' then avg_review_score end),
            max(case when delivery_bucket='late' then revenue end)
        from {m}.mart_delivery_review_impact""").fetchone()
    i["one_star_multiplier"] = round(row[0] / row[1], 1)
    i["late_avg_score"], i["ontime_avg_score"] = round(row[2], 2), round(row[3], 2)
    i["late_revenue"] = round(row[4], 2)

    # revenue at risk: annualized spend of customers whose LAST delivered order was late and rated <= 2
    i["revenue_at_risk"] = round(q1(con, f"""
        with last_orders as (
            select customer_unique_id, payment_value, is_late, review_score,
                   row_number() over (partition by customer_unique_id order by purchased_at desc) rn
            from {m}.fct_orders where order_status = 'delivered'
        )
        select coalesce(sum(c.lifetime_value), 0)
        from last_orders lo join {m}.dim_customers c using (customer_unique_id)
        where lo.rn = 1 and lo.is_late and lo.review_score <= 2"""), 2)

    top = con.execute(f"""
        with ranked as (
            select lifetime_value, ntile(10) over (order by lifetime_value desc) as decile
            from {m}.mart_rfm_segments)
        select sum(case when decile = 1 then lifetime_value else 0 end) / sum(lifetime_value),
               0.10 from ranked""").fetchone()
    i["top_decile_revenue_share"] = round(top[0], 3)

    seg = con.execute(f"""
        select sum(case when rfm_segment in ('champions','big_spenders_recent') then lifetime_value else 0 end) / sum(lifetime_value),
               sum(case when rfm_segment in ('champions','big_spenders_recent') then 1 else 0 end) * 1.0 / count(*)
        from {m}.mart_rfm_segments""").fetchone()
    i["top_segment_revenue_share"], i["top_segment_customer_share"] = round(seg[0], 3), round(seg[1], 3)

    i["repeat_rate"] = round(q1(con, f"""
        select avg(case when lifetime_orders > 1 then 1.0 else 0.0 end) from {m}.dim_customers"""), 4)

    worst = con.execute(f"""
        select customer_state, late_delivery_rate, orders from {m}.mart_state_performance
        where orders > 200 order by late_delivery_rate desc limit 1""").fetchone()
    i["worst_state"], i["worst_state_late_rate"] = worst[0], round(worst[1], 3)
    con.close()
    return i

MEMO = """# Decision Memo - Revenue & Retention Priorities

**To:** Head of Operations | **From:** Analytics | **Re:** Where we are losing revenue and what to do about it

*All figures computed directly from the warehouse marts by `scripts/compute_insights.py` - re-run after every data refresh.*

## The headline

Across **{orders:,} orders** from **{customers:,} customers** in **{states} states**
(total revenue **R$ {revenue:,.0f}**, AOV **R$ {aov:,.2f}**), one operational problem
dominates customer experience: **late delivery**.

## Finding 1 - Late deliveries poison reviews

{late_rate:.1%} of delivered orders miss the estimated date. Those orders receive
**{one_star_multiplier}x more 1-star reviews** than on-time orders (avg score
{late_avg_score} vs {ontime_avg_score}). Review scores are the storefront's trust
signal - this is a direct conversion drag.

**Recommendation:** renegotiate carrier SLAs on the worst lanes and add a
proactive "running late" notification. State **{worst_state}** has the worst late
rate ({worst_state_late_rate:.1%}) among high-volume states - pilot there first.

## Finding 2 - R$ {revenue_at_risk:,.0f} of lifetime value is at immediate risk

Customers whose **most recent** delivery was late AND rated <= 2 represent
**R$ {revenue_at_risk:,.0f}** in lifetime value. These are the most likely silent
churners. **Recommendation:** trigger a service-recovery voucher within 48h of a
late delivery + low review.

## Finding 3 - Revenue is concentrated - protect the top

The top revenue decile of customers generates **{top_decile_revenue_share:.0%}
of revenue**; the champions/big-spender RFM segments are
{top_segment_customer_share:.0%} of customers but {top_segment_revenue_share:.0%}
of revenue. Repeat purchase rate is only {repeat_rate:.1%}.
**Recommendation:** a priority-shipping guarantee for champion segments costs
little (they are few) and shields the revenue core.
"""

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default="data/olist.duckdb")
    args = ap.parse_args()
    ins = compute(args.db)
    ins = {k: (float(v) if hasattr(v, "quantize") else v) for k, v in ins.items()}
    with open("reports/insights.json", "w") as f:
        json.dump(ins, f, indent=2)
    with open("reports/decision_memo.md", "w") as f:
        f.write(MEMO.format(**ins))
    print(json.dumps(ins, indent=2))
