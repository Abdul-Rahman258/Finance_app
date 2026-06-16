import streamlit as st
import pandas as pd
import plotly.express as px
import os
import json

from data_processor import read_excel_file, identify_columns, process_data, get_specific_cells, clean_currency
from sheets_manager import connect_to_sheets, update_sheet
from ai_advisor import get_financial_advice

st.set_page_config(page_title="Personal Finance Manager", layout="wide")

st.title("💰 Personal Finance Manager & AI Advisor")

# Sidebar for Configuration
st.sidebar.header("Configuration")

if "GEMINI_API_KEY" in st.secrets:
    api_key = st.secrets["GEMINI_API_KEY"]
    st.sidebar.success("✅ Gemini API Key loaded from secrets.")
else:
    api_key = st.sidebar.text_input("Gemini API Key", type="password", help="Get your key from Google AI Studio")
creds_file = "credentials.json"

# Check for secrets or file
if "gcp_service_account" in st.secrets:
    st.sidebar.success("✅ Google Sheets Credentials loaded from secrets.")
elif os.path.exists(creds_file):
    st.sidebar.success("✅ Google Sheets Credentials found (file).")
else:
    st.sidebar.warning("⚠️ Google Sheets credentials not found.")

# File Uploader
uploaded_file = st.file_uploader("Upload your Monthly Bank Statement (Excel)", type=["xlsx", "xls"])
header_row = st.number_input("Header Row Index (0-based)", min_value=0, value=0, help="Change this if your file has metadata rows at the top.")

# Balance Configuration
st.subheader("Balance Configuration")
st.info("Enter the cell addresses for Opening and Closing balances (e.g., B2, B3) to verify your data.")
col_b1, col_b2 = st.columns(2)
with col_b1:
    opening_cell = st.text_input("Opening Balance Cell", placeholder="e.g. B2")
with col_b2:
    closing_cell = st.text_input("Closing Balance Cell", placeholder="e.g. B3")

if uploaded_file:
    # Read metadata if cells provided
    metadata = {}
    if opening_cell or closing_cell:
        # Need to read file again or reset pointer? 
        # UploadedFile acts like a file object, so we might need to seek(0)
        uploaded_file.seek(0)
        metadata = get_specific_cells(uploaded_file, {'Opening': opening_cell, 'Closing': closing_cell})
        uploaded_file.seek(0) # Reset for main read

    df = read_excel_file(uploaded_file, header_row)
    
    if df is not None:
        st.subheader("1. Data Preview")
        st.dataframe(df.head())
        
        # Column Mapping
        st.subheader("2. Column Mapping")
        st.info("We tried to automatically identify your columns. Please verify them below.")
        
        # Get initial mapping
        if 'mapping' not in st.session_state:
            with st.spinner("Analyzing columns with AI..."):
                st.session_state.mapping = identify_columns(df, api_key)
        
        mapping = st.session_state.mapping
        
        col1, col2, col3 = st.columns(3)
        with col1:
            date_col = st.selectbox("Date Column", df.columns, index=df.columns.get_loc(mapping.get("Date")) if mapping.get("Date") in df.columns else 0)
        with col2:
            desc_col = st.selectbox("Description Column", df.columns, index=df.columns.get_loc(mapping.get("Description")) if mapping.get("Description") in df.columns else 0)
        with col3:
            cat_col = st.selectbox("Category Column (Optional)", ["None"] + list(df.columns), index=df.columns.get_loc(mapping.get("Category")) + 1 if mapping.get("Category") in df.columns else 0)
            
        col4, col5 = st.columns(2)
        with col4:
            debit_col = st.selectbox("Debit Column (Expense)", ["None"] + list(df.columns), index=df.columns.get_loc(mapping.get("Debit")) + 1 if mapping.get("Debit") in df.columns else 0)
        with col5:
            credit_col = st.selectbox("Credit Column (Income)", ["None"] + list(df.columns), index=df.columns.get_loc(mapping.get("Credit")) + 1 if mapping.get("Credit") in df.columns else 0)

        final_mapping = {
            "Date": date_col,
            "Description": desc_col,
            "Category": cat_col if cat_col != "None" else None,
            "Debit": debit_col if debit_col != "None" else None,
            "Credit": credit_col if credit_col != "None" else None
        }
        
        # Check for duplicates
        if len(set(final_mapping.values())) < len(final_mapping):
            st.warning("⚠️ You have selected the same column for multiple fields. Please ensure each field is mapped to a unique column.")
        
        # Process Data
        with st.spinner("Processing data and categorizing with AI (this may take a moment)..."):
            result, error = process_data(df, final_mapping, api_key)
        
        if error:
            st.error(f"Error processing data: {error}")
        else:
            summary_df, detailed_df = result
            
            st.subheader("3. Monthly Summary")
            
            # Metrics
            total_income = summary_df['Credit'].sum()
            total_expense = summary_df['Debit'].sum()
            net_flow = total_income - total_expense
            
            # Reconciliation Section
            if metadata:
                st.markdown("### ⚖️ Balance Reconciliation")
                r1, r2, r3, r4 = st.columns(4)
                
                op_bal = clean_currency(metadata.get('Opening', 0))
                cl_bal_actual = clean_currency(metadata.get('Closing', 0))
                cl_bal_calc = op_bal + net_flow
                diff = cl_bal_actual - cl_bal_calc
                
                r1.metric("Opening Balance", f"PKR {op_bal:,.2f}")
                r2.metric("Calculated Closing", f"PKR {cl_bal_calc:,.2f}")
                r3.metric("Actual Closing", f"PKR {cl_bal_actual:,.2f}")
                r4.metric("Difference", f"PKR {diff:,.2f}", delta_color="off" if abs(diff) < 1 else "inverse")
                
                if abs(diff) > 1:
                    st.warning(f"⚠️ Difference: PKR {diff:,.2f}")
                else:
                    st.success("✅ Balance Reconciled!")
            
            # Financial Overview (Always Show)
            st.markdown("### 💰 Financial Overview")
            m1, m2, m3 = st.columns(3)
            m1.metric("Total Received (Income)", f"PKR {total_income:,.2f}")
            m2.metric("Total Spent (Expense)", f"PKR {total_expense:,.2f}")
            m3.metric("Net Flow", f"PKR {net_flow:,.2f}", delta_color="normal")

            # Charts
            st.markdown("### Expenditure & Income Breakdown")
            c1, c2 = st.columns(2)
            
            with c1:
                st.markdown("#### 💸 Expenses by Category")
                expense_df = summary_df[summary_df['Debit'] > 0]
                if not expense_df.empty:
                    fig_exp = px.pie(expense_df, values='Debit', names='Category', title='Expense by Category', hole=0.4)
                    st.plotly_chart(fig_exp, use_container_width=True)
                else:
                    st.info("No expenses found.")
            
            with c2:
                st.markdown("#### 🏪 Top Merchants (Places)")
                # Aggregate by Merchant from detailed_df
                if 'Merchant' in detailed_df.columns:
                    merchant_exp = detailed_df[detailed_df['Debit'] > 0].groupby('Merchant')['Debit'].sum().reset_index().sort_values('Debit', ascending=False).head(10)
                    if not merchant_exp.empty:
                        fig_merch = px.bar(merchant_exp, x='Debit', y='Merchant', orientation='h', title='Top 10 Spending Places')
                        st.plotly_chart(fig_merch, use_container_width=True)
                    else:
                        st.info("No merchant data found.")
            
            with st.expander("View Detailed Data (with AI Categorization)"):
                st.dataframe(detailed_df)
                
            # Google Sheets Sync
            st.markdown("---")
            st.subheader("4. Sync to Google Sheets")
            
            # Option to upload credentials.json directly
            creds_file_upload = st.file_uploader("Upload credentials.json (Optional - for easier setup)", type="json", help="Download this from Google Cloud Console -> Service Accounts -> Keys")
            
            sheet_name = st.text_input("Google Sheet Name", "My Finances")
            
            if st.button("Update Google Sheet"):
                with st.spinner("Connecting to Google Sheets..."):
                    # Save uploaded creds to a temp file if provided
                    creds_path = None
                    if creds_file_upload:
                        import tempfile
                        with tempfile.NamedTemporaryFile(delete=False, suffix=".json") as tmp:
                            tmp.write(creds_file_upload.getvalue())
                            creds_path = tmp.name
                    
                    # Connect (prioritizes upload, then secrets, then local file)
                    client = connect_to_sheets(credentials_path=creds_path if creds_path else "credentials.json")
                    
                    if client:
                        with st.spinner("Updating Sheet..."):
                            # Prepare data for Google Sheets
                            # 1. Start with detailed_df
                            sheet_df = detailed_df.copy()
                            
                            # Use Short Description if available
                            if 'Short Description' in sheet_df.columns:
                                sheet_df['Description'] = sheet_df['Short Description']
                            
                            # 2. Calculate Running Balance
                            opening_bal = clean_currency(metadata.get('Opening', 0)) if metadata else 0
                            sheet_df['Net'] = sheet_df['Credit'].fillna(0) - sheet_df['Debit'].fillna(0)
                            sheet_df['Balance'] = sheet_df['Net'].cumsum() + opening_bal
                            
                            # 3. Format Columns
                            target_cols = ['Date', 'Description', 'Credit', 'Debit', 'Balance', 'Category']
                            for col in target_cols:
                                if col not in sheet_df.columns:
                                    sheet_df[col] = 0.0 if col in ['Credit', 'Debit', 'Balance'] else ""
                            sheet_df = sheet_df[target_cols]
                            
                            # --- Construct the Final Sheet Content (List of Lists) ---
                            final_data = []
                            
                            # Header
                            final_data.append(sheet_df.columns.tolist())
                            
                            # Data Rows
                            final_data.extend(sheet_df.astype(str).values.tolist())
                            
                            # Total Row
                            total_credit = sheet_df['Credit'].sum()
                            total_debit = sheet_df['Debit'].sum()
                            total_bal = sheet_df['Balance'].iloc[-1] if not sheet_df.empty else 0
                            
                            final_data.append(["", "TOTAL", total_credit, total_debit, total_bal, ""])
                            
                            # Spacer
                            final_data.append(["", "", "", "", "", ""])
                            final_data.append(["", "", "", "", "", ""])
                            
                            # --- Summary Tables (Graphs) ---
                            
                            # 1. Expense by Category
                            final_data.append(["EXPENSE BY CATEGORY", "", "", "", "", ""])
                            final_data.append(["Category", "Amount", "", "", "", ""])
                            cat_summary = sheet_df[sheet_df['Debit'] > 0].groupby('Category')['Debit'].sum().reset_index().sort_values('Debit', ascending=False)
                            for _, row in cat_summary.iterrows():
                                final_data.append([row['Category'], row['Debit'], "", "", "", ""])
                                
                            # Spacer
                            final_data.append(["", "", "", "", "", ""])
                            
                            # 2. Top Merchants
                            final_data.append(["TOP MERCHANTS", "", "", "", "", ""])
                            final_data.append(["Merchant", "Amount", "", "", "", ""])
                            merch_summary = sheet_df[sheet_df['Debit'] > 0].groupby('Description')['Debit'].sum().reset_index().sort_values('Debit', ascending=False).head(10)
                            for _, row in merch_summary.iterrows():
                                final_data.append([row['Description'], row['Debit'], "", "", "", ""])

                            # Custom Worksheet Name (Month-Year)
                            ws_name = "Summary"
                            if not sheet_df.empty:
                                try:
                                    # Get date from first row
                                    first_date = pd.to_datetime(sheet_df['Date'].iloc[0])
                                    ws_name = first_date.strftime("%b %Y") # e.g. Aug 2024
                                except:
                                    pass

                            # Pass lists directly to update_sheet, need to update sheets_manager to handle list
                            # For now, let's modify update_sheet to convert DataFrame if needed, OR 
                            # we can wrap this list into a structure. 
                            # Let's send the list and update sheets_manager to accept list.
                            
                            result = update_sheet(client, sheet_name, final_data, ws_name_override=ws_name)
                            st.success(result)
                    else:
                        st.error("Failed to authenticate with Google Sheets. Please upload a valid credentials.json file or check your secrets.")
                        
            # AI Advice
            st.subheader("5. AI Financial Advisor")
            if st.button("Get Expenditure Reduction Advice"):
                if not api_key:
                    st.error("Please enter your Gemini API Key in the sidebar.")
                else:
                    with st.spinner("Consulting the AI Advisor..."):
                        advice = get_financial_advice(summary_df, api_key)
                        st.markdown(advice)
                        
    else:
        st.error("Could not read the Excel file.")
