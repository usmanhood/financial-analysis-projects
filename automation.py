import pandas as pd
import numpy as np

def run_reconciliation():
    print("Starting financial reconciliation automation...")
    
    # 1. Load the cleaned data
    try:
        df = pd.read_csv('data/cleaned_superstore.csv')
    except FileNotFoundError:
        print("Error: cleaned_superstore.csv not found. Did you run cleaning.py?")
        return
        
    # Ensure order_date is treated as dates, not text
    df['order_date'] = pd.to_datetime(df['order_date'])
    
    # 2. Extract Month and Year for grouping
    df['month_year'] = df['order_date'].dt.to_period('M')
    
    # 3. Calculate Actual Totals per month
    monthly_summary = df.groupby('month_year').agg(
        actual_sales=('sales', 'sum'),
        actual_profit=('profit', 'sum'),
        total_orders=('order_id', 'nunique')
    ).reset_index()
    
    # Convert date periods back to standard text strings for exporting/charting
    monthly_summary['month_year'] = monthly_summary['month_year'].astype(str)
    
    # 4. Simulate "Expected" external bank/payment data
    # In the real world, you'd load a bank statement here. We will copy our actuals,
    # but artificially introduce a discrepancy in one month to prove our system catches errors.
    monthly_summary['expected_sales'] = monthly_summary['actual_sales']
    
    if len(monthly_summary) > 5:
        # Intentionally adding a fake $1,250.50 missing payment in the 6th month
        monthly_summary.at[5, 'expected_sales'] = monthly_summary.at[5, 'actual_sales'] + 1250.50 
    
    # 5. The Core Reconciliation Logic
    monthly_summary['variance'] = monthly_summary['expected_sales'] - monthly_summary['actual_sales']
    
    # Flag as MATCHED or UNMATCHED (allowing a tiny $0.01 tolerance for rounding)
    monthly_summary['status'] = np.where(abs(monthly_summary['variance']) <= 0.01, 'MATCHED', 'UNMATCHED')
    
    # 6. Calculate Opening and Closing Balances (Running total of profit)
# 6. Calculate Balances & Month-over-Month (MoM) Growth
    monthly_summary['opening_balance'] = monthly_summary['actual_profit'].shift(1).fillna(0).cumsum()
    monthly_summary['closing_balance'] = monthly_summary['opening_balance'] + monthly_summary['actual_profit']
    
    # Calculate percentage change for Sales and Profit
    monthly_summary['mom_sales_growth'] = monthly_summary['actual_sales'].pct_change() * 100
    monthly_summary['mom_profit_growth'] = monthly_summary['actual_profit'].pct_change() * 100
    
    # Fill the very first month's empty data with 0
    monthly_summary['mom_sales_growth'] = monthly_summary['mom_sales_growth'].fillna(0)
    monthly_summary['mom_profit_growth'] = monthly_summary['mom_profit_growth'].fillna(0)
    
    # Round financial columns to 2 decimal places
    cols_to_round = ['actual_sales', 'actual_profit', 'expected_sales', 'variance', 'opening_balance', 'closing_balance', 'mom_sales_growth', 'mom_profit_growth']
    monthly_summary[cols_to_round] = monthly_summary[cols_to_round].round(2)
    
    # Round financial columns to 2 decimal places so it looks like real currency
    cols_to_round = ['actual_sales', 'actual_profit', 'expected_sales', 'variance', 'opening_balance', 'closing_balance']
    monthly_summary[cols_to_round] = monthly_summary[cols_to_round].round(2)
    
    # 7. Save the final reconciliation report
    output_path = 'data/reconciliation_summary.csv'
    monthly_summary.to_csv(output_path, index=False)
    
    # 8. Print a terminal summary
    unmatched_count = len(monthly_summary[monthly_summary['status'] == 'UNMATCHED'])
    
    print("-" * 40)
    print("RECONCILIATION COMPLETE")
    print(f"Months processed: {len(monthly_summary)}")
    print(f"Discrepancies found: {unmatched_count} (Flagged as UNMATCHED)")
    print(f"Summary saved to: {output_path}")
    print("-" * 40)
    
    # Display the mismatched rows right in the terminal
    if unmatched_count > 0:
        print("\nATTENTION! The following months did not match expected totals:")
        mismatches = monthly_summary[monthly_summary['status'] == 'UNMATCHED']
        for _, row in mismatches.iterrows():
            print(f" - {row['month_year']}: Expected ${row['expected_sales']}, Actual ${row['actual_sales']}. Variance: ${row['variance']}")
            
if __name__ == "__main__":
    run_reconciliation()