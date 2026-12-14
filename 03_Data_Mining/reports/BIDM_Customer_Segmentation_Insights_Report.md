# Financial Transaction Intelligence Platform
## Customer Segmentation and Insights Report — Data Science

### 1. Objective
Group customers by behaviour so the business can treat each group differently (offers, limits, monitoring) instead of treating all customers the same. K-Means clustering is the suitable technique because there are no pre-existing segment labels: the algorithm discovers groups from behaviour alone. This complements the fraud classification model, which answers a different question (is this transaction fraudulent?).

### 2. Data
- Customer dimension: 2,000 customers. Only 1,219 appear in the transaction fact table; 781 customers (39%) have no transactions at all and are reported separately as an inactive group rather than forced into behavioural clusters.
- One row per active customer with behavioural features aggregated from 13,305,915 transactions: transaction count, total and average spend, online share, chip share, night-time share, error rate, refund rate, distinct merchant categories and merchants, cards used, and days since last transaction (recency).
- Skewed features were log-transformed and all features standardised before clustering, so large-money variables do not dominate distance calculations.

### 3. Method
K-Means was run for k = 2 to 8. The elbow in inertia and the silhouette score were inspected together; silhouette values were low overall (0.176 at k = 2, 0.171 at k = 3, 0.171 at k = 4, 0.145 at k = 5, 0.125 at k = 6; an earlier unscaled silhouette calculation was corrected), showing customer behaviour overlaps rather than forming sharply separated groups. The selection rule in code is explicit: among k = 3-6, choose the highest silhouette, which gives k = 4 (0.171, marginally above k = 3 at 0.171). The k = 3-6 window is a business constraint set before selection, because two segments are too coarse to support distinct customer actions, even though k = 2 has the highest silhouette overall (0.176); cluster sizes at k = 4 are 14, 713, 353 and 139. This trade-off is stated openly: statistical separation favours k = 2, actionability requires at least three segments.

![Silhouette score by k](charts/kmeans_silhouette.png)

*Figure 1: Silhouette score by number of clusters. Separation is weak; k=4 was chosen for interpretability among k=3-6.*

### 4. Segments (1,219 active customers)
| Segment | Customers | Avg transactions | Avg total spend | Online share | Recency | Reading |
|---|---|---|---|---|---|---|
| 0 | 14 | 5,976 | 293,252 | 10% | ~1,214 days | Tiny dormant group: formerly active, inactive for about 3 years; highest historical labelled fraud rate, but too small for firm conclusions |
| 1 | 713 | 11,798 | 617,592 | 7% | active | Core customers: high activity and high spend, mostly card-present |
| 2 | 353 | 7,181 | 264,766 | 8% | active | Moderate customers: lower activity and spend, chip-leaning |
| 3 | 139 | 16,370 | 729,807 | 37% | active | Digital-first power users: most active, highest spend, online-heavy |

Plus 781 inactive customers with no transactions. Demographically, segment 2 is the lowest-income group (average yearly income about $34,300 versus about $49,000-49,700 for segments 1 and 3), segment 1 has the highest credit scores and most cards, and the tiny dormant segment 0 carries the highest debt with the lowest credit scores. Gender balance is near 51% female in segments 1-3, so segmentation is behavioural rather than demographic.

### 5. Insights
- **Inactivity is the biggest customer story:** 39% of the customer base never transacts. Reactivation or account-review campaigns should target this group before fine-grained behavioural offers.
- **Online is the risk channel:** online transactions have a 0.84% fraud rate and contribute 65.8% of all fraud, versus 0.099% for chip and 0.029% for swipe. Fraud controls should concentrate on the online channel.
- **Geography and category patterns are extreme:** Italy shows 65.0% fraud on 4,706 labelled transactions (23.0% of all fraud), and categories such as computers/electronics and precious metals have fraud rates above 6%, while tolls and utilities have none. These patterns look synthetic and must be validated with data owners before business action.
- **Fraud by segment (2019):** segment 2 has the highest fraud rate (0.211%), then segment 1 (0.183%), while the digital-first segment 3 is lowest (0.105%) despite its online share. Segment-level monitoring should therefore not focus only on online-heavy customers.
- **Year effects are uneven:** labelled fraud rates swing from 0.004% (2011) to 0.31% (2010), reflecting labelling/generation changes rather than a smooth business trend.

![Fraud rate by customer segment in 2019](charts/fraud_rate_by_segment.png)

*Figure 2: 2019 fraud rate by customer segment. Segment 2 is highest; the digital-first segment 3 is lowest.*

![Fraud rate by channel](charts/fraud_rate_by_channel.png)

*Figure 3: Fraud rate by channel; online is the risk channel.*

![Fraud rate by year](charts/fraud_rate_by_year.png)

*Figure 4: Labelled fraud rate by year, showing uneven labelling across years.*

### 6. Limitations
- Silhouette scores are low: segments are useful behavioural summaries, not natural kinds. Borderline customers could move groups with small data changes. Stability checks confirm this: adjusted Rand index averaged 0.77 across random seeds (minimum 0.20) and 0.68 across 80% bootstrap samples (minimum 0.18), so segment membership for borderline customers is not stable and segments must be presented as approximate groupings.
- Segment 0 contains only 14 customers; its averages are unstable.
- Features aggregate ten years, so recent behaviour change inside a customer is hidden. A production segmentation would use a rolling recent window.
- 781 inactive customers have no behaviour to cluster; demographic-only grouping was deliberately avoided.

### 7. Recommendations
1. Run a reactivation programme for the 781 inactive customers and measure response before investing in finer segmentation.
2. Protect the digital-first segment with strong online authentication rather than friction-heavy checks, since it is high value and comparatively low fraud.
3. Apply closer transaction monitoring to segments 1 and 2, where 2019 fraud rates were highest.
4. Refresh segments quarterly on a rolling window and track migration between segments.

### 8. Deliverables
Segmentation code (`kmeans_segments.py`), customer-to-segment mapping (`customer_segments.csv`), segment profiles (`segment_profile.csv`), k-selection table (`k_selection.csv`), and insight tables/charts (`outputs/insights/`).
