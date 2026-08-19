import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
                              roc_auc_score, confusion_matrix, roc_curve)

# 1. Load Data
df = pd.read_csv("credit_applicants.csv")

# 2. EDA & Feature Engineering
default_rate = df['default'].mean() * 100
missing_cibil_pct = df['credit_bureau_score'].isna().mean() * 100
df['is_thin_file'] = df['credit_bureau_score'].isna().astype(int)

# 3. Train/Test Split (75/25, stratified)
X = df.drop(columns=['applicant_id', 'default'])
y = df['default']
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.25, random_state=42, stratify=y
)

# 4. Median Imputation (Computed on TRAIN split only)
train_median_cibil = X_train['credit_bureau_score'].median()
X_train['credit_bureau_score'] = X_train['credit_bureau_score'].fillna(train_median_cibil)
X_test['credit_bureau_score'] = X_test['credit_bureau_score'].fillna(train_median_cibil)

# 5. Encoding and Scaling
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

# 6. Train Models
log_reg = LogisticRegression(random_state=42).fit(X_train_final, y_train)
dt_clf = DecisionTreeClassifier(random_state=42).fit(X_train_final, y_train)

# 7. Evaluate and Export Metrics
models = {'Logistic Regression': log_reg, 'Decision Tree': dt_clf}
metrics_list = []
roc_curve_data = {}

with open("model_evaluation_metrics.txt", "w") as f:
    f.write(f"EDA Checks:\nExact Default Rate: {default_rate:.2f}%\nMissing Bureau Score: {missing_cibil_pct:.2f}%\n\n")
    f.write("--- Confusion Matrices ---\n")
    
    for name, model in models.items():
        y_pred = model.predict(X_test_final)
        y_prob = model.predict_proba(X_test_final)[:, 1]
        
        auc = roc_auc_score(y_test, y_prob)
        metrics_list.append({
            'Model': name,
            'Accuracy': accuracy_score(y_test, y_pred),
            'Precision': precision_score(y_test, y_pred, zero_division=0),
            'Recall': recall_score(y_test, y_pred),
            'F1 Score': f1_score(y_test, y_pred),
            'ROC AUC': auc
        })
        
        f.write(f"\n{name}:\n{confusion_matrix(y_test, y_pred)}\n")

        # Same train/test split and the same predicted probabilities used for
        # ROC AUC above are reused here to build the saved ROC curve.
        fpr, tpr, _ = roc_curve(y_test, y_prob)
        roc_curve_data[name] = (fpr, tpr, auc)
        
    comparison_df = pd.DataFrame(metrics_list).set_index('Model')
    f.write("\n--- Model Comparison Table ---\n")
    f.write(comparison_df.round(4).to_string())
    f.write("\n\n--- ROC Curve ---\n")
    f.write("Saved to roc_curve.png (Logistic Regression + Decision Tree, "
            "same train/test split, AUC annotated in legend).\n")

# 8. ROC Curve plot (both models, same split, AUC in legend)
plt.figure(figsize=(7, 6))
for name, (fpr, tpr, auc) in roc_curve_data.items():
    plt.plot(fpr, tpr, linewidth=2, label=f"{name} (AUC = {auc:.3f})")
plt.plot([0, 1], [0, 1], linestyle="--", color="gray", linewidth=1, label="Random classifier (AUC = 0.500)")
plt.xlabel("False Positive Rate")
plt.ylabel("True Positive Rate")
plt.title("ROC Curve — Logistic Regression vs Decision Tree\n(identical 75/25 stratified train/test split, random_state=42)")
plt.legend(loc="lower right")
plt.tight_layout()
plt.savefig("roc_curve.png", dpi=150)
plt.close()

print("Pipeline script generated. Execute it using: !python credit_risk_pipeline.py")
print("ROC curve saved to roc_curve.png")
