import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from fpdf import FPDF
import os
import warnings

# Suppress minor seaborn warnings for a cleaner terminal output
warnings.filterwarnings('ignore')

def generate_charts(df):
    print("Generating visual analytics...")
    
    # Ensure the charts folder exists
    os.makedirs('charts', exist_ok=True)
    
    # 1. Sales by Category (Bar Chart)
    plt.figure(figsize=(10, 5))
    sns.barplot(data=df, x='category', y='sales', estimator=sum, errorbar=None, palette='viridis')
    plt.title('Total Sales by Category')
    plt.tight_layout()
    plt.savefig('charts/sales_by_category.png')
    plt.close()
    
    # 2. Monthly Trend (Line Chart)
    df['order_date'] = pd.to_datetime(df['order_date'])
    df['month_year'] = df['order_date'].dt.to_period('M').astype(str)
    monthly_sales = df.groupby('month_year')['sales'].sum().reset_index()
    
    plt.figure(figsize=(12, 5))
    sns.lineplot(data=monthly_sales, x='month_year', y='sales', marker='o', color='#2b7bba')
    plt.title('Monthly Sales Trend')
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.savefig('charts/monthly_trend.png')
    plt.close()
    
    # 3. Profit by Region (Bar Chart)
    plt.figure(figsize=(10, 5))
    sns.barplot(data=df, x='region', y='profit', estimator=sum, errorbar=None, palette='coolwarm')
    plt.title('Total Profit by Region')
    plt.tight_layout()
    plt.savefig('charts/profit_by_region.png')
    plt.close()
    
    print(" - Charts saved successfully in the 'charts/' directory.")

def generate_pdf():
    print("Compiling Executive PDF Report...")
    pdf = FPDF()
    
    # --- PAGE 1: Summary & Trends ---
    pdf.add_page()
    pdf.set_font("Arial", 'B', 18)
    pdf.cell(0, 10, txt="Financial & Sales Analytics Report", ln=True, align='C')
    
    pdf.set_font("Arial", 'I', 12)
    pdf.cell(0, 10, txt="Automated Reconciliation & Business Insights", ln=True, align='C')
    pdf.ln(10)
    
    # Load Reconciliation Data for the Executive Summary
    try:
        recon_df = pd.read_csv('data/reconciliation_summary.csv')
        unmatched = len(recon_df[recon_df['status'] == 'UNMATCHED'])
        total_sales = recon_df['actual_sales'].sum()
        total_profit = recon_df['actual_profit'].sum()
    except FileNotFoundError:
        unmatched = "Unknown"
        total_sales = 0
        total_profit = 0
        
    # Summary Section
    pdf.set_font("Arial", 'B', 14)
    pdf.cell(0, 10, txt="1. Executive Summary", ln=True)
    pdf.set_font("Arial", '', 12)
    pdf.cell(0, 10, txt=f"   - Total Recorded Revenue: ${total_sales:,.2f}", ln=True)
    pdf.cell(0, 10, txt=f"   - Total Net Profit: ${total_profit:,.2f}", ln=True)
    pdf.cell(0, 10, txt=f"   - Audit Flags (Unmatched Months): {unmatched}", ln=True)
    pdf.ln(10)
    
    # Insert First Chart
    pdf.set_font("Arial", 'B', 14)
    pdf.cell(0, 10, txt="2. Revenue Tracking", ln=True)
    if os.path.exists('charts/monthly_trend.png'):
        pdf.image('charts/monthly_trend.png', x=15, w=180)
        
    # --- PAGE 2: Categorical Breakdown ---
    pdf.add_page()
    pdf.set_font("Arial", 'B', 14)
    pdf.cell(0, 10, txt="3. Category & Regional Breakdown", ln=True)
    pdf.ln(5)
    
    if os.path.exists('charts/sales_by_category.png'):
        pdf.image('charts/sales_by_category.png', x=15, w=180)
        pdf.ln(5)
        
    if os.path.exists('charts/profit_by_region.png'):
        pdf.image('charts/profit_by_region.png', x=15, w=180)
        
    # Save the document
    output_filename = "report_output.pdf"
    pdf.output(output_filename)
    print(f" - Document generated: {output_filename}")

if __name__ == "__main__":
    try:
        # Load the clean dataset to generate charts
        clean_data = pd.read_csv('data/cleaned_superstore.csv')
        
        generate_charts(clean_data)
        generate_pdf()
        
        print("-" * 40)
        print("REPORTING MODULE COMPLETE")
        print("-" * 40)
        
    except FileNotFoundError:
        print("Error: Could not find 'cleaned_superstore.csv'. Run cleaning.py first.")