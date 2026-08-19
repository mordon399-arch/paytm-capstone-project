import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression

# 1. Load Data & Prepare Splits
df = pd.read_csv("credit_applicants.csv")
df['is_thin_file'] = df['credit_bureau_score'].isna().astype(int)

X = df.drop(columns=['applicant_id', 'default'])
y = df['default']
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, random_state=42, stratify=y
)

# 2. Imputation & Preprocessing
train_median_cibil = X_train['credit_bureau_score'].median()
X_train['credit_bureau_score'] = X_train['credit_bureau_score'].fillna(train_median_cibil)
X_test['credit_bureau_score'] = X_test['credit_bureau_score'].fillna(train_median_cibil)

numeric_features = ['age', 'monthly_income_inr', 'existing_loans_count', 
                    'credit_utilization_ratio', 'upi_monthly_inflow_inr', 
                    'bounced_payments_count', 'credit_bureau_score', 'is_thin_file']
categorical_features = ['employment_type']

preprocessor = ColumnTransformer(
    transformers=[
        ('num', StandardScaler(), numeric_features),
        ('cat', OneHotEncoder(drop='first', sparse_output=False), categorical_features)
    ]
)

X_train_processed = preprocessor.fit_transform(X_train)
X_test_processed = preprocessor.transform(X_test)
feature_names = numeric_features + list(preprocessor.named_transformers_['cat'].get_feature_names_out(categorical_features))
X_train_final = pd.DataFrame(X_train_processed, columns=feature_names)
X_test_final = pd.DataFrame(X_test_processed, columns=feature_names)

# 3. Train Logistic Regression
log_reg = LogisticRegression(random_state=42).fit(X_train_final, y_train)

# 4. Predict Probabilities & Generate Pricing Table
y_test_probs = log_reg.predict_proba(X_test_final)[:, 1]
pricing_df = pd.DataFrame({'true_default': y_test.values, 'pred_prob': y_test_probs})

# 4 Risk Tiers (Quartiles) — also capture the underlying probability-bucket edges
pricing_df['risk_tier'], prob_bin_edges = pd.qcut(
    pricing_df['pred_prob'], q=4,
    labels=['Tier 1 (Low Risk)', 'Tier 2 (Med-Low)', 'Tier 3 (Med-High)', 'Tier 4 (High Risk)'],
    retbins=True,
)

# Illustrative interest-rate RANGE per tier (lower risk -> lower rate band).
# Ranges are deliberately kept non-overlapping and increasing, centered loosely
# around the single-point rates previously used (12% / 16% / 22% / 28%), widened
# to a +/-2pp illustrative band per tier so each tier communicates a pricing
# range rather than one fixed number, as required by the brief.
rate_range_mapping = {
    'Tier 1 (Low Risk)': '10%\u201312%',
    'Tier 2 (Med-Low)': '13%\u201316%',
    'Tier 3 (Med-High)': '17%\u201322%',
    'Tier 4 (High Risk)': '23%\u201328%',
}
pricing_df['interest_rate_range'] = pricing_df['risk_tier'].map(rate_range_mapping)

# Human-readable predicted-probability bucket/range per tier, taken directly
# from the quartile bin edges produced by pd.qcut above (not hand-picked).
prob_range_mapping = {}
tier_labels = ['Tier 1 (Low Risk)', 'Tier 2 (Med-Low)', 'Tier 3 (Med-High)', 'Tier 4 (High Risk)']
for i, label in enumerate(tier_labels):
    lo, hi = prob_bin_edges[i], prob_bin_edges[i + 1]
    prob_range_mapping[label] = f"{lo:.1%}\u2013{hi:.1%}"
pricing_df['probability_bucket'] = pricing_df['risk_tier'].map(prob_range_mapping)

pricing_table = pricing_df.groupby(
    ['risk_tier', 'probability_bucket', 'interest_rate_range'], observed=False
).agg(
    applicant_count=('true_default', 'count'),
    actual_default_rate=('true_default', 'mean')
).dropna().reset_index()

pricing_table['actual_default_rate'] = (pricing_table['actual_default_rate'] * 100).round(2).astype(str) + '%'
pricing_table = pricing_table[
    ['risk_tier', 'probability_bucket', 'interest_rate_range', 'applicant_count', 'actual_default_rate']
]
pricing_table.to_csv("risk_pricing_table.csv", index=False)

print("--- Risk-Based Pricing Table Generated ---")
print(pricing_table.to_string(index=False))

# Also emit the table as a ready-to-paste Markdown block for the README.
with open("risk_pricing_table.md", "w") as f:
    f.write("| Risk Tier | Predicted Default-Probability Bucket | Interest-Rate Range | Applicants | Observed Default Rate |\n")
    f.write("|---|---|---|---|---|\n")
    for _, row in pricing_table.iterrows():
        f.write(
            f"| {row['risk_tier']} | {row['probability_bucket']} | {row['interest_rate_range']} | "
            f"{row['applicant_count']} | {row['actual_default_rate']} |\n"
        )
print("\nMarkdown table written to risk_pricing_table.md")
