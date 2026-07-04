# Decision Memo - Revenue & Retention Priorities

**To:** Head of Operations | **From:** Analytics | **Re:** Where we are losing revenue and what to do about it

*All figures computed directly from the warehouse marts by `scripts/compute_insights.py` - re-run after every data refresh.*

## The headline

Across **100,000 orders** from **94,096 customers** in **27 states**
(total revenue **R$ 14,999,560**, AOV **R$ 151.51**), one operational problem
dominates customer experience: **late delivery**.

## Finding 1 - Late deliveries poison reviews

8.1% of delivered orders miss the estimated date. Those orders receive
**6.9x more 1-star reviews** than on-time orders (avg score
2.38 vs 4.28). Review scores are the storefront's trust
signal - this is a direct conversion drag.

**Recommendation:** renegotiate carrier SLAs on the worst lanes and add a
proactive "running late" notification. State **PB** has the worst late
rate (9.9%) among high-volume states - pilot there first.

## Finding 2 - R$ 701,380 of lifetime value is at immediate risk

Customers whose **most recent** delivery was late AND rated <= 2 represent
**R$ 701,380** in lifetime value. These are the most likely silent
churners. **Recommendation:** trigger a service-recovery voucher within 48h of a
late delivery + low review.

## Finding 3 - Revenue is concentrated - protect the top

The top revenue decile of customers generates **31%
of revenue**; the champions/big-spender RFM segments are
17% of customers but 30%
of revenue. Repeat purchase rate is only 5.1%.
**Recommendation:** a priority-shipping guarantee for champion segments costs
little (they are few) and shields the revenue core.
