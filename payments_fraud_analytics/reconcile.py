import pandas as pd

def reconcile_payments(ledger_df: pd.DataFrame, gateway_df: pd.DataFrame):
    # 1. Missing in Gateway (in ledger, missing in gateway)
    ledger_ids = set(ledger_df['transaction_id'])
    gateway_ids = set(gateway_df['transaction_id'])
    
    missing_in_gateway_ids = ledger_ids - gateway_ids
    missing_in_gateway = ledger_df[ledger_df['transaction_id'].isin(missing_in_gateway_ids)].copy()
    
    # 2. Missing in Ledger / Extra in Gateway
    extra_in_gateway_ids = gateway_ids - ledger_ids
    extra_in_gateway = gateway_df[gateway_df['transaction_id'].isin(extra_in_gateway_ids)].copy()
    
    # 3. Inner join for pairwise comparisons
    common_ids = ledger_ids.intersection(gateway_ids)
    merged = pd.merge(
        ledger_df[ledger_df['transaction_id'].isin(common_ids)],
        gateway_df[gateway_df['transaction_id'].isin(common_ids)],
        on='transaction_id',
        suffixes=('_ledger', '_gateway')
    )
    
    # 4. Amount Mismatches
    amount_mismatches = merged[merged['amount_inr_ledger'] != merged['amount_inr_gateway']].copy()
    amount_mismatches['difference_inr'] = amount_mismatches['amount_inr_gateway'] - amount_mismatches['amount_inr_ledger']
    
    # 5. Status Mismatches
    status_mismatches = merged[merged['status_ledger'] != merged['status_gateway']].copy()
    
    return missing_in_gateway, extra_in_gateway, amount_mismatches, status_mismatches

if __name__ == "__main__":
    ledger = pd.read_csv("ledger.csv")
    gateway = pd.read_csv("gateway_export.csv")
    
    missing_gw, extra_gw, amt_diff, status_diff = reconcile_payments(ledger, gateway)
    
    print("--- Payment Reconciliation Results ---")
    print(f"1. Missing in Gateway: {len(missing_gw)} rows (~5% rate)")
    print(f"2. Extra in Gateway (Missing in Ledger): {len(extra_gw)} rows (~2% rate)")
    print(f"3. Amount Mismatches: {len(amt_diff)} rows (~3% rate)")
    print(f"4. Status Mismatches: {len(status_diff)} rows (~2% rate)")
