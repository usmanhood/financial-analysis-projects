import pandas as pd
import os

def clean_data():
    print("Starting data cleaning process...")
    
    # 1. Define file paths
    raw_file_path = 'data/superstore.csv'
    cleaned_file_path = 'data/cleaned_superstore.csv'
    
    # Check if the raw file exists before trying to read it
    if not os.path.exists(raw_file_path):
        print(f"Error: Could not find '{raw_file_path}'. Make sure you named the file exactly 'superstore.csv' and put it inside the 'data' folder.")
        return None
        
    # 2. Load the dataset
    # (Using windows-1252 encoding as Kaggle datasets often have special characters)
    df = pd.read_csv(raw_file_path, encoding='windows-1252')
    initial_rows = len(df)
    
    # 3. Standardize column names 
    # (Converts "Customer Name" to "customer_name" so it is easier to code with later)
    df.columns = df.columns.str.lower().str.replace(' ', '_').str.replace('-', '_')
    
    # 4. Fix Date Formats
    # Converts text strings into actual time-series data
    df['order_date'] = pd.to_datetime(df['order_date'], format='mixed')
    df['ship_date'] = pd.to_datetime(df['ship_date'], format='mixed')
    
    # 5. Remove any exact duplicates
    df = df.drop_duplicates()
    duplicates_removed = initial_rows - len(df)
    
    # 6. Handle missing values (sometimes postal codes are blank)
    if 'postal_code' in df.columns:
        df['postal_code'] = df['postal_code'].fillna('00000')
    
    # 7. Save the newly cleaned data
    df.to_csv(cleaned_file_path, index=False)
    
    print("-" * 30)
    print("CLEANING COMPLETE")
    print(f"Original rows: {initial_rows}")
    print(f"Duplicates removed: {duplicates_removed}")
    print(f"Final rows: {len(df)}")
    print(f"Cleaned file saved to: {cleaned_file_path}")
    print("-" * 30)
    
    return df

# This ensures the script runs automatically when we type 'python cleaning.py'
if __name__ == "__main__":
    clean_data()