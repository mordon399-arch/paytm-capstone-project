import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

# 1. Load the transaction behaviour dataset
behaviour_df = pd.read_csv("txn_behaviour.csv")

# 2. Select numeric behavioural features
features = ['txn_hour', 'is_new_device', 'txn_amount_inr']
X_behav = behaviour_df[features]

# 3. Standardize the features
scaler = StandardScaler()
X_behav_scaled = scaler.fit_transform(X_behav)

# 4. Run Isolation Forest (Contamination rate = 15/265 as per rubric)
contamination_rate = 15 / 265
iso_forest = IsolationForest(random_state=42, contamination=contamination_rate)
behaviour_df['anomaly_prediction'] = iso_forest.fit_predict(X_behav_scaled)

# 5. Check Recall against the seeded ground truth
seeded_anomalies = behaviour_df[behaviour_df['txn_id'].str.startswith('BTXNA')]
total_seeded = len(seeded_anomalies)
correctly_flagged = len(seeded_anomalies[seeded_anomalies['anomaly_prediction'] == -1])

recall = (correctly_flagged / total_seeded) * 100

print(f"Total transactions analyzed: {len(behaviour_df)}")
print(f"Contamination rate applied: {contamination_rate:.4f} (15/265)")
print(f"Seeded anomalies successfully flagged: {correctly_flagged} out of {total_seeded}")
print(f"Isolation Forest Recall: {recall:.2f}%")
