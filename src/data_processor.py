import pandas as pd
import google.generativeai as genai
import json
import os

def read_excel_file(file, header_row=0):
    """Reads the uploaded Excel file into a pandas DataFrame."""
    try:
        df = pd.read_excel(file, header=header_row)
        return df
    except Exception as e:
        return None

def get_specific_cells(file, cell_addresses):
    """
    Reads specific cells from the Excel file.
    cell_addresses: dict of {'Label': 'B2'}
    Returns: dict of {'Label': value}
    """
    try:
        # Read first few rows as headerless to get metadata
        # Assuming metadata is in top 20 rows
        df = pd.read_excel(file, header=None, nrows=20)
        
        results = {}
        for label, address in cell_addresses.items():
            if not address: continue
            
            # Parse address (e.g., "B2")
            col_str = "".join(filter(str.isalpha, address)).upper()
            row_str = "".join(filter(str.isdigit, address))
            
            if not col_str or not row_str:
                results[label] = None
                continue
                
            # Convert Col "A" -> 0, "B" -> 1
            col_idx = 0
            for char in col_str:
                col_idx = col_idx * 26 + (ord(char) - ord('A') + 1)
            col_idx -= 1 # 0-based
            
            row_idx = int(row_str) - 1 # 0-based
            
            try:
                val = df.iloc[row_idx, col_idx]
                results[label] = val
            except:
                results[label] = None
                
        return results
    except Exception as e:
        print(f"Error reading cells: {e}")
        return {}

def identify_columns(df, api_key=None):
    """
    Identifies standard columns (Date, Description, Category, Amount, Type) 
    using heuristics or Gemini AI.
    """
    columns = df.columns.tolist()
    
    # Basic Heuristics
    mapping = {
        "Date": None,
        "Description": None,
        "Category": None,
        "Amount": None,
        "Type": None
    }
    
    # Simple keyword matching
    for col in columns:
        col_lower = str(col).lower()
        if "date" in col_lower or "time" in col_lower:
            mapping["Date"] = col
        elif "desc" in col_lower or "detail" in col_lower or "narrative" in col_lower:
            mapping["Description"] = col
        elif "cat" in col_lower or "type" in col_lower:
            mapping["Category"] = col
        elif "debit" in col_lower or "withdrawal" in col_lower:
            mapping["Debit"] = col
        elif "credit" in col_lower or "deposit" in col_lower:
            mapping["Credit"] = col
            
    # If we have an API key, use Gemini for smarter mapping
    if api_key:
        try:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-pro')
            
            prompt = f"""
            I have a spreadsheet with the following columns: {columns}.
            I need to map them to these standard fields: Date, Description, Category, Debit, Credit.
            Return a JSON object where keys are the standard fields and values are the best matching column name from the list.
            If no good match is found for a field, set it to null.
            Only return the JSON.
            """
            
            response = model.generate_content(prompt)
            text = response.text.strip()
            # Clean up potential markdown code blocks
            if text.startswith("```json"):
                text = text[7:-3]
            elif text.startswith("```"):
                text = text[3:-3]
                
            ai_mapping = json.loads(text)
            # Update mapping with AI results, preferring AI over heuristics
            for k, v in ai_mapping.items():
                if v in columns:
                    mapping[k] = v
                    
        except Exception as e:
            print(f"AI Mapping failed: {e}")
            
    return mapping

def categorize_transactions_ai(descriptions, api_key):
    """
    Uses Gemini to categorize transactions into Merchant (Place) and Category (Thing).
    Optimized for Pakistani context.
    """
    if not api_key:
        return {}

    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel('gemini-2.0-flash')
        
        mapping = {}
        
        # Batch process
        chunk_size = 50
        unique_descs = list(set(descriptions))
        
        for i in range(0, len(unique_descs), chunk_size):
            chunk = unique_descs[i:i+chunk_size]
            
            prompt = f"""
            Analyze these bank transaction descriptions (many are from Pakistan).
            
            Task:
            1. Extract the **Merchant/Entity**: The specific place, person, or company.
               - IGNORE "POS Transaction STAN", "STAN", "Money Received from", "Raast P2P Fund transfer to".
               - Example: "NAHEED SUPER MARKET - POS Transaction..." -> "Naheed Super Market"
               - Example: "Raast P2P Fund transfer to FAHEEM..." -> "Faheem"
            2. Identify the **Category**: The purpose (e.g., Groceries, Medical, Clothing, Transfer, Utilities, Cash Withdrawal, Income).
            
            Descriptions: {chunk}
            
            Return ONLY a valid JSON object where keys are the exact descriptions provided and values are objects with "Merchant" and "Category".
            Example:
            {{
                "AGA KHAN HOSP AND ME - POS Transaction...": {{"Merchant": "Aga Khan Hospital", "Category": "Medical"}},
                "FOODPANDA KARACHI": {{"Merchant": "Foodpanda", "Category": "Food"}}
            }}
            """
            
            try:
                response = model.generate_content(prompt)
                text = response.text.strip()
                if text.startswith("```json"): text = text[7:-3]
                elif text.startswith("```"): text = text[3:-3]
                
                batch_mapping = json.loads(text)
                mapping.update(batch_mapping)
            except Exception as e:
                print(f"Batch AI failed: {e}")
                
        return mapping

    except Exception as e:
        print(f"AI Categorization failed: {e}")
        return {}

def clean_currency(x):
    """
    Cleans currency strings:
    - Removes commas
    - Handles 'PKR' or other symbols if present
    - Converts to float
    """
    if isinstance(x, (int, float)):
        return x
    if isinstance(x, str):
        # Remove commas
        clean = x.replace(',', '').strip()
        # Remove currency symbols if any (simple check)
        clean = clean.replace('PKR', '').replace('Rs', '').strip()
        try:
            return float(clean)
        except:
            return 0.0
    return 0.0

def categorize_transactions_fallback(description):
    """
    Regex-based fallback for categorization when AI fails or for common patterns.
    Returns (Merchant, Category)
    """
    desc = str(description).upper()
    
    # 0. Custom User Overrides (Specific P2P transfers used for services)
    if "ABDUR RAHMAN BAIG" in desc: return "Indrive (JazzCash)", "Transport"
    if "SYED SIKANDER ALI" in desc: return "Water Bottle", "Utilities"
    if "1BILL" in desc: return "SMIT", "Education"
    if "HAFSA" in desc: return "Phopho", "Income" if "RECEIVED" in desc else "Transfer"
    if "MIRZA" in desc: return "Raeed", "Transfer"
    if "ADEEL NAEEM" in desc: return "Baba", "Income" if "RECEIVED" in desc else "Transfer"
    if "1-LINK" in desc: return "ATM", "Cash Withdrawal"
    if "MISHANZ" in desc or "MISHNAZ" in desc: return "Imam Hospital", "Medical"

    # 1. Taxes and Fees (General Pattern)
    if "WITHHOLDING TAX" in desc or "WHT" in desc: return "FBR/Bank", "Tax"
    if "TAX" in desc: return "Tax", "Tax"
    if "CHARGES" in desc or "FEE" in desc: return "Bank Charges", "Fees & Charges"

    # 2. Transfers (Raast, IBFT, Funds Transfer)
    if "RAAST" in desc or "IBFT" in desc or "FUND TRANSFER" in desc or "MONEY RECEIVED" in desc:
        # Try to extract name
        merchant = "Transfer"
        if "TO " in desc:
            parts = desc.split("TO ")
            if len(parts) > 1:
                merchant = parts[1].split(" ")[0] # Grab first word after TO
        elif "FROM " in desc:
            parts = desc.split("FROM ")
            if len(parts) > 1:
                merchant = parts[1].split(" ")[0]
        
        category = "Income" if "RECEIVED" in desc else "Transfer"
        return merchant.title(), category

    # 2. Cash / ATM
    if "ATM" in desc or "CASH WITHDRAWAL" in desc:
        return "ATM", "Cash Withdrawal"
        
    # 3. Common Pakistani Merchants
    if "K-ELECTRIC" in desc or "KE BILL" in desc: return "K-Electric", "Utilities"
    if "DARAZ" in desc: return "Daraz", "Shopping"
    if "FOODPANDA" in desc: return "Foodpanda", "Food"
    if "CAREEM" in desc or "UBER" in desc or "INDRAIVE" in desc: return "Careem/Uber", "Transport"
    if "NAHEED" in desc: return "Naheed Super Market", "Groceries"
    if "IMTIAZ" in desc: return "Imtiaz Super Market", "Groceries"
    if "CHASE" in desc: return "Chase", "Shopping"
    if "BIN HASHIM" in desc: return "Bin Hashim", "Groceries"
    if "J. " in desc or "J JUNAID" in desc: return "J. Junaid Jamshed", "Shopping"
    if "KHAADI" in desc: return "Khaadi", "Shopping"
    if "SUI SOUTHERN" in desc or "SSGC" in desc: return "SSGC", "Utilities"
    if "PTCL" in desc: return "PTCL", "Utilities"
    
    # 4. POS Transactions (Generic)
    if "POS TRANSACTION" in desc:
        # Try to extract merchant name before " - POS"
        parts = desc.split(" - POS")
        if len(parts) > 0:
            return parts[0].title(), "Shopping"
            
    return "Unknown", "Uncategorized"

def process_data(df, mapping, api_key=None):
    """
    Aggregates data by Category and Month based on the mapping.
    Returns (summary_df, detailed_df), error
    """
    # Rename columns to standard names
    inv_mapping = {v: k for k, v in mapping.items() if v}
    df_renamed = df.rename(columns=inv_mapping)
    
    # Deduplicate columns
    df_renamed = df_renamed.loc[:, ~df_renamed.columns.duplicated()]
    
    if "Date" not in df_renamed.columns:
        return None, "Missing required column: Date"

    # Filter out non-transaction rows (Opening/Closing Balance, Totals)
    if "Description" in df_renamed.columns:
        exclude_keywords = ["OPENING BALANCE", "CLOSING BALANCE", "BROUGHT FORWARD", "TOTAL"]
        df_renamed = df_renamed[~df_renamed['Description'].astype(str).str.upper().apply(lambda x: any(k in x for k in exclude_keywords))]

    # Handle Amount (Debit/Credit) using clean_currency
    if "Debit" in df_renamed.columns and "Credit" in df_renamed.columns:
        df_renamed['Debit'] = df_renamed['Debit'].apply(clean_currency)
        df_renamed['Credit'] = df_renamed['Credit'].apply(clean_currency)
        df_renamed['Amount'] = df_renamed['Credit'] - df_renamed['Debit']
    elif "Amount" in df_renamed.columns:
        df_renamed['Amount'] = df_renamed['Amount'].apply(clean_currency)
        # Infer Debit/Credit if not present
        df_renamed['Debit'] = df_renamed['Amount'].apply(lambda x: abs(x) if x < 0 else 0)
        df_renamed['Credit'] = df_renamed['Amount'].apply(lambda x: x if x > 0 else 0)
    else:
        return None, "Missing Amount information (need Debit/Credit or Amount column)."

    # Ensure Date is datetime
    try:
        df_renamed['Date'] = pd.to_datetime(df_renamed['Date'])
    except:
        return None, "Could not convert Date column to datetime objects."

    # Extract Month
    df_renamed['Month'] = df_renamed['Date'].dt.strftime('%Y-%m')
    
    # Categorization Logic
    if "Description" in df_renamed.columns:
        descriptions = df_renamed['Description'].dropna().astype(str).tolist()
        
        # Get AI Mapping
        ai_mapping = categorize_transactions_ai(descriptions, api_key)
        
        # Apply Mapping with Fallback
        def get_merchant_cat(desc):
            desc_str = str(desc)
            # Try AI first
            ai_res = ai_mapping.get(desc_str, {})
            merchant = ai_res.get("Merchant", "Unknown")
            category = ai_res.get("Category", "Uncategorized")
            
            # If AI failed or returned Unknown/Uncategorized, use Fallback
            if merchant == "Unknown" or category == "Uncategorized":
                fb_merchant, fb_category = categorize_transactions_fallback(desc_str)
                # Only override if still unknown
                if merchant == "Unknown": merchant = fb_merchant
                if category == "Uncategorized": category = fb_category
            
            # Shorten Description for Sheet
            # Use Merchant Name as the description if available and not "Unknown"
            # Otherwise use the original description, possibly truncated
            short_desc = merchant if merchant != "Unknown" else desc_str
            # Capitalize first letter of each word for "human formish" look
            short_desc = str(short_desc).title()
                
            return merchant, category, short_desc

        # Apply to DataFrame
        # This is a bit inefficient doing it row by row but safe
        df_renamed['Merchant'], df_renamed['Category'], df_renamed['Short Description'] = zip(*df_renamed['Description'].apply(get_merchant_cat))
            
    else:
        df_renamed['Merchant'] = "Unknown"
        df_renamed['Short Description'] = df_renamed['Description'] if 'Description' in df_renamed.columns else ""
        if "Category" not in df_renamed.columns:
            df_renamed['Category'] = "Uncategorized"
        
    # Group by Month and Category for Summary
    summary = df_renamed.groupby(['Month', 'Category'])[['Debit', 'Credit', 'Amount']].sum().reset_index()
        
    return (summary, df_renamed), None
