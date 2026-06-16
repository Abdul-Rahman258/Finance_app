import pandas as pd
import numpy as np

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

def test_number_parsing():
    # Simulate the issue
    # Case 1: String with comma
    data = {
        'Debit': ['9,372.51', '1,000', '500.00', 9372.51]
    }
    df = pd.DataFrame(data)
    
    print("Original Data:")
    print(df)
    
    # Current logic in data_processor.py (simplified)
    # df_renamed['Debit'] = pd.to_numeric(df_renamed['Debit'], errors='coerce').fillna(0)
    
    # Test current logic
    try:
        df['Debit_Current'] = pd.to_numeric(df['Debit'], errors='coerce').fillna(0)
        print("\nCurrent Logic Result:")
        print(df['Debit_Current'])
    except Exception as e:
        print(f"\nCurrent Logic Failed: {e}")

    # Test Proposed Logic
    df['Debit_New'] = df['Debit'].apply(clean_currency)
    print("\nNew Logic Result:")
    print(df['Debit_New'])
    
    # Check if 9372.51 became 937251 somewhere?
    # If the user has European formatting: 9.372,51 -> this might be ambiguous
    # But user said "9372.51"
    
if __name__ == "__main__":
    test_number_parsing()
