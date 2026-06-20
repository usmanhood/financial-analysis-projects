import streamlit as st
import pandas as pd
import os
import io
import plotly.express as px

# 1. Page Configuration
st.set_page_config(page_title="Financial Analytics Dashboard", layout="wide")

st.title("📊 Financial & Sales Analytics Dashboard")
st.write("Automated Reconciliation, Dynamic Filtering & IAS/IFRS Compliant Reporting")

# --- FILE UPLOADER & DATA PIPELINE ---
st.sidebar.header("📁 Data Pipeline Engine")
st.sidebar.write("Upload raw CSV to clean and reconcile.")

uploaded_file = st.sidebar.file_uploader("Drop Raw Data Here", type=["csv"])

def process_uploaded_data(df):
    with st.spinner("Executing Data Cleaning Protocol..."):
        clean_df = df.copy()

        # Standardize column names
        clean_df.columns = (
            clean_df.columns
            .str.lower()
            .str.replace(' ', '_')
            .str.replace('-', '_')
        )

        # Convert dates
        if 'order_date' in clean_df.columns:
            clean_df['order_date'] = pd.to_datetime(
                clean_df['order_date'],
                format='mixed',
                errors='coerce'
            )

        if 'ship_date' in clean_df.columns:
            clean_df['ship_date'] = pd.to_datetime(
                clean_df['ship_date'],
                format='mixed',
                errors='coerce'
            )

        # Remove duplicates
        clean_df = clean_df.drop_duplicates()

        # Handle missing postal codes
        if 'postal_code' in clean_df.columns:
            clean_df['postal_code'] = clean_df['postal_code'].fillna('00000')

        # Ensure financial columns exist
        if 'sales' not in clean_df.columns:
            clean_df['sales'] = 0

        if 'profit' not in clean_df.columns:
            clean_df['profit'] = 0

        # ===============================
        # AUTOMATED RECONCILIATION ENGINE
        # ===============================

        clean_df['year_month'] = clean_df['order_date'].dt.to_period('M')

        recon_df = (
            clean_df.groupby('year_month')[['sales', 'profit']]
            .sum()
            .reset_index()
        )

        recon_df['year_month'] = recon_df['year_month'].astype(str)

        recon_df.rename(
            columns={
                'sales': 'actual_sales',
                'profit': 'actual_profit'
            },
            inplace=True
        )

        # Previous month sales become expected sales
        recon_df['expected_sales'] = recon_df['actual_sales'].shift(1)

        # First month
        recon_df['expected_sales'] = recon_df['expected_sales'].fillna(
            recon_df['actual_sales']
        )

        # Variance
        recon_df['variance'] = (
            recon_df['actual_sales']
            - recon_df['expected_sales']
        )

        # Variance percentage
        recon_df['variance_pct'] = (
            recon_df['variance']
            / recon_df['expected_sales']
        ) * 100

        # Materiality threshold = 5%
        recon_df['status'] = recon_df['variance_pct'].apply(
            lambda x: "MATCHED"
            if abs(x) <= 5
            else "UNMATCHED"
        )

        # Round values
        recon_df = recon_df.round({
            'actual_sales': 2,
            'actual_profit': 2,
            'expected_sales': 2,
            'variance': 2,
            'variance_pct': 2
        })

        # Extract year
        clean_df['year'] = clean_df['order_date'].dt.year

        return clean_df, recon_df

# Load Data into Session State with Encoding Fix
if uploaded_file is not None:
    try:
        raw_df = pd.read_csv(uploaded_file, encoding='utf-8')
    except UnicodeDecodeError:
        uploaded_file.seek(0)
        raw_df = pd.read_csv(uploaded_file, encoding='windows-1252')

    clean_data, recon_data = process_uploaded_data(raw_df)
    st.session_state['clean_df'] = clean_data
    st.session_state['recon_df'] = recon_data
    st.sidebar.success("Pipeline Execution Complete!")

if 'clean_df' not in st.session_state or 'recon_df' not in st.session_state:
    st.info("👈 Please upload a raw CSV file in the sidebar to initiate the pipeline.")
    st.stop()

clean_df = st.session_state['clean_df']
recon_df = st.session_state['recon_df']

# --- DYNAMIC DATE FILTER ---
st.sidebar.header("📅 Filter Dashboard")
min_date = clean_df['order_date'].min().date()
max_date = clean_df['order_date'].max().date()

date_selection = st.sidebar.date_input(
    "Select Date Range", value=(min_date, max_date), min_value=min_date, max_value=max_date
)

if len(date_selection) == 2:
    start_date, end_date = date_selection
    mask = (clean_df['order_date'].dt.date >= start_date) & (clean_df['order_date'].dt.date <= end_date)
    filtered_df = clean_df.loc[mask]
else:
    filtered_df = clean_df
    start_date, end_date = min_date, max_date

# --- EXECUTIVE SUMMARY & METRICS ---
st.header("1. Executive Summary & Insights")
col1, col2, col3 = st.columns(3)
col1.metric("Selected Revenue", f"${filtered_df['sales'].sum():,.2f}")
col2.metric("Selected Profit", f"${filtered_df['profit'].sum():,.2f}")

unmatched_count = len(
    recon_df[recon_df['status'] == 'UNMATCHED']
)

col3.metric("Audit Flags", unmatched_count)

if unmatched_count > 0:
    st.warning(
        f"⚠️ {unmatched_count} month(s) contain material variances and require review."
    )
else:
    st.success(
        "✅ No material variances detected."
    )

# --- ADVANCED VISUAL ANALYTICS ---
st.header("2. Deep-Dive Visual Analytics")
tab1, tab2, tab3 = st.tabs(["🌍 Regional Breakdown", "📦 Product Performance", "📈 Revenue Trends"])

with tab1:
    st.subheader("Sales Distribution by Region")
    if 'region' in filtered_df.columns:
        fig_pie = px.pie(filtered_df, values='sales', names='region', hole=0.4, color_discrete_sequence=px.colors.sequential.RdBu)
        st.plotly_chart(fig_pie, use_container_width=True)

with tab2:
    st.subheader("Top 10 Products by Revenue")
    if 'product_name' in filtered_df.columns:
        top_products = filtered_df.groupby('product_name')['sales'].sum().reset_index().sort_values(by='sales', ascending=False).head(10)
        fig_bar = px.bar(top_products, x='sales', y='product_name', orientation='h', color='sales', color_continuous_scale='Blues')
        fig_bar.update_layout(yaxis={'categoryorder': 'total ascending'})
        st.plotly_chart(fig_bar, use_container_width=True)

with tab3:
    st.subheader("Sales vs. Profit Over Time")
    daily_trends = filtered_df.groupby(filtered_df['order_date'].dt.date)[['sales', 'profit']].sum().reset_index()
    fig_line = px.line(daily_trends, x='order_date', y=['sales', 'profit'])
    st.plotly_chart(fig_line, use_container_width=True)

# --- RECONCILIATION TABLE ---
st.header("3. Automated Reconciliation Engine")

st.write(
    "Current month sales are compared with previous month sales. "
    "Variances exceeding ±5% are flagged for management review."
)

def highlight_status(val):
    if val == "UNMATCHED":
        return "background-color:#ff4b4b;color:white"
    return "background-color:#00cc96;color:black"

display_cols = [
    'year_month',
    'actual_sales',
    'actual_profit',
    'expected_sales',
    'variance',
    'variance_pct',
    'status'
]

st.dataframe(
    recon_df[display_cols]
    .style
    .map(highlight_status, subset=['status']),
    use_container_width=True
)

# --- DYNAMIC INCOME STATEMENT ---
st.header("4. Income Statement")
st.write("Generate a detailed IFRS-formatted Income Statement for a specific fiscal year.")

# Extract unique years and create a dropdown menu
unique_years = sorted(clean_df['year'].dropna().unique())
selected_year = st.selectbox("Select Fiscal Year:", unique_years)

# Filter data strictly for the selected year
year_df = clean_df[clean_df['year'] == selected_year]

# Calculate the Income Statement figures
total_revenue = year_df['sales'].sum()
net_income = year_df['profit'].sum()
total_costs = total_revenue - net_income

gross_profit = total_revenue + net_income

cogs = total_revenue - gross_profit

operating_expenses = gross_profit - net_income

ebit = net_income

interest_and_taxes = 0

# Build the formatted detailed P&L table
income_statement_data = {
    "Line Item": [
        "Revenue (Sales)",
        "(Less) Cost of Goods Sold (COGS)",
        "Gross Profit",
        "(Less) Operating Expenses",
        "Operating Profit (EBIT)",
        "(Less) Interest & Taxes",
        "Net Income"
    ],
    f"Amount (FY {selected_year})": [
        f"${total_revenue:,.2f}",
        f"(${cogs:,.2f})",
        f"${gross_profit:,.2f}",
        f"(${operating_expenses:,.2f})",
        f"${ebit:,.2f}",
        f"(${interest_and_taxes:,.2f})",
        f"${net_income:,.2f}"
    ]
}

income_statement_df = pd.DataFrame(income_statement_data)

# Display the statement cleanly on the dashboard
st.table(income_statement_df)

# Create the download file in memory
output = io.BytesIO()
with pd.ExcelWriter(output, engine='openpyxl') as writer:
    income_statement_df.to_excel(writer, sheet_name=f'Income Statement {selected_year}', index=False)
    year_df.to_excel(writer, sheet_name='Raw Ledger Backup', index=False)
excel_data = output.getvalue()

# A single, clean download button
st.download_button(
    label=f"📥 Download FY {selected_year} Income Statement",
    data=excel_data,
    file_name=f"FY_{selected_year}_Income_Statement.xlsx",
    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
)