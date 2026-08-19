## Part 2: Credit Risk & Lending ML

### Preprocessing Note: Median Imputation & Leakage Prevention
`credit_bureau_score` is missing for the 20% of applicants who are "thin-file" (new to credit) — this is not random missingness, it's structural, so the missing values are first captured as their own signal via the `is_thin_file` flag *before* any imputation happens. The dataset is then split into train/test *before* computing any fill value, and the median used to fill missing bureau scores is computed strictly from the training split's non-missing values. That train-derived median is then applied to both the training and test splits.

This ordering matters for two reasons. First, computing the median from the full dataset (train+test combined) would leak information from the test set into a value used to train the model — the test set is supposed to represent genuinely unseen data, and any statistic computed across both splits violates that. Second, the median (rather than the mean) is preferred here specifically because `credit_bureau_score` is bounded and can be skewed by outlier applicants at either end of the 300–900 range; the median is more robust to that skew than the mean, and thin-file applicants are, by construction, exactly the population most likely to sit at unusual points in the distribution. The same train-only-fit logic applies to the `StandardScaler` and categorical encoding used later in the pipeline, for the same leakage-prevention reason.

### Stratified Split & Encoding Choices
The 75/25 train/test split is **stratified on `default`** (`stratify=y` in `train_test_split`,
`random_state=42`). Stratification matters here because the overall default rate is only
~20% — an unstratified random split can, by chance, land the test set with a noticeably
different default rate than the training set, which would make the reported metrics (recall
and precision especially, since both are sensitive to class balance) less representative of
how the model would perform on the true population. Stratifying pins the positive-class
proportion to be (approximately) equal in both splits, so the split itself doesn't introduce
extra variance into the evaluation.

`employment_type` is encoded with **one-hot encoding** (`OneHotEncoder(drop='first')`) rather
than label/ordinal encoding, because its three categories (salaried, self_employed, gig) have
no natural ordering — label-encoding them as 0/1/2 would implicitly tell a linear model like
Logistic Regression that "gig" is numerically "greater than" salaried, which is a meaningless
and potentially bias-introducing artifact. One-hot encoding avoids imposing that fake ordering.
`drop='first'` avoids the dummy-variable trap (perfect multicollinearity) for the linear model.

### Bias-Awareness Note
Even without explicit gender, race, or location fields in our dataset, the features `employment_type`, `monthly_income_inr`, and `credit_bureau_score` can easily act as correlated proxies for protected attributes in a real-world deployment.
For instance, `employment_type` (particularly the "gig" category) may disproportionately capture younger demographics or specific socioeconomic groups heavily reliant on platform-based work. Similarly, `monthly_income_inr` often reflects historical gender pay gaps; penalizing lower incomes heavily can inadvertently bias the model against female applicants. Lastly, the `credit_bureau_score` itself is a lagging indicator of financial access. Using it without nuance can perpetuate systemic inequalities, as marginalized groups historically have less access to formal credit, leading to thin files or lower baseline scores.

To mitigate these risks before the model goes live, I recommend implementing a **maker-checker human-in-the-loop governance step**. Specifically, any thin-file applicant (new to credit) who is automatically declined by the model should be routed to a human credit analyst for a secondary review. This ensures that the alternate data signals (like UPI inflows) are evaluated fairly and that the algorithm does not systematically lock out unbanked populations.

Beyond the individual-feature risks above, there is a compounding concern: these proxies are correlated with each other, not just with the outcome. An applicant with a "gig" employment type is also more likely to have irregular `monthly_income_inr` and a thin or absent `credit_bureau_score`, so a model can end up penalizing the same underlying group three times over through three different features. This kind of compounded proxy effect is harder to detect than a single biased feature, because no individual variable looks obviously discriminatory in isolation — it only becomes visible when outcomes are sliced by demographic group, which this dataset has no fields for. That absence is itself a governance risk: without demographic labels, the team cannot directly measure disparate impact and has to rely on proxy audits instead.

Beyond the human-in-the-loop step, two further controls are worth adding: regular fairness audits comparing approval and pricing outcomes across income bands, employment types, and thin-file status; and a documented model card recording which features were treated as sensitive-proxy risks and why, so future retraining doesn't silently reintroduce the same bias through a new variable. Governance here isn't a one-time launch check — it needs revisiting whenever the feature set or training population shifts.

### Risk-Based Pricing Table

Using the logistic regression's predicted default probabilities on the held-out test
split, applicants are bucketed into 4 quartile-based risk tiers. Each tier is assigned an
**illustrative interest-rate range** (rather than a single fixed rate) so the pricing reflects
a band a pricing committee could operate within, not one point estimate. The predicted-probability
bucket for each tier is taken directly from the `pd.qcut` quartile bin edges. The observed
default rate is monotonically increasing from Tier 1 to Tier 4, confirming the tiers are
correctly rank-ordering risk.

| Risk Tier | Predicted Default-Probability Bucket | Interest-Rate Range | Applicants | Observed Default Rate |
|---|---|---|---|---|
| Tier 1 (Low Risk) | 0.5%–3.6% | 10%–12% | 25 | 8.0% |
| Tier 2 (Med-Low) | 3.6%–14.8% | 13%–16% | 25 | 12.0% |
| Tier 3 (Med-High) | 14.8%–34.6% | 17%–22% | 25 | 20.0% |
| Tier 4 (High Risk) | 34.6%–94.6% | 23%–28% | 25 | 40.0% |

**Rate-range assumptions:** ranges are illustrative, centered loosely on Paytm Postpaid-style
BNPL pricing, and widen slightly at the high-risk end to reflect greater pricing uncertainty
for thin-tail default probabilities. They are non-overlapping and strictly increasing tier to
tier, consistent with the observed default-rate ordering above. Full generation logic lives in
`risk_pricing_engine.py`; the same table is also committed as `risk_pricing_table.csv` and
`risk_pricing_table.md`.

### ROC Curve

Both classifiers are evaluated on the identical 75/25 stratified train/test split
(`random_state=42`) using their predicted probabilities for the positive (`default=1`) class.
The ROC curve for both models, with AUC annotated in the legend, is saved to
[`roc_curve.png`](roc_curve.png) by `credit_risk_pipeline.py`. Logistic Regression's curve sits
well above the diagonal (AUC 0.719) while the Decision Tree's curve tracks close to the random-
classifier diagonal (AUC 0.519), consistent with the accuracy/precision/recall gap between the
two models reported above.



| Model | Accuracy | Precision | Recall | F1 Score | ROC AUC |
| ----- | ----- | ----- | ----- | ----- | ----- |
| Logistic Regression | 0.7600 | 0.3889 | 0.3500 | 0.3684 | 0.7188 |
| Decision Tree | 0.6500 | 0.2222 | 0.3000 | 0.2553 | 0.5188 |
| Isolation Forest (Anomalies) | - | - | 73.33% | - | - |

**Recommendation:** I recommend deploying the **Logistic Regression** classifier for Paytm Postpaid. It significantly outperforms the Decision Tree across all key metrics, providing a much stronger ROC AUC (0.7188 vs 0.5188) and higher overall accuracy (76% vs 65%). Crucially, Logistic Regression outputs well-calibrated, monotonic predicted probabilities, which are absolutely essential for accurately bucketing users into the Risk-Based Pricing tiers. Paired with the Isolation Forest (which successfully caught 73.33% of extreme transaction anomalies), this creates a highly interpretable and robust credit decisioning pipeline.
