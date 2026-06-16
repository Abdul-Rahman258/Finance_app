import sys
import os
import pandas as pd

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from data_processor import clean_currency, categorize_transactions_fallback, process_data

def test_fixes():
    print("--- Testing Number Cleaning ---")
    assert clean_currency("9,372.51") == 9372.51
    assert clean_currency("1,000") == 1000.0
    assert clean_currency(500.5) == 500.5
    print("Number cleaning passed!")

    print("\n--- Testing Fallback Categorization ---")
    examples = [
        ("AGA KHAN HOSP AND ME - POS Transaction STAN (303678)", "Shopping"), # Fallback might miss specific hospital unless added, but POS -> Shopping
        ("Raast P2P Fund transfer to FAHEEM SHAMEEM KHAN", "Transfer"),
        ("1-Link ATM Cash Withdrawa", "Cash Withdrawal"),
        ("FOODPANDA KARACHI", "Food"),
        ("POS TRANSACTION - NAHEED SUPER MARKET", "Shopping") # Should catch POS
    ]
    
    for desc, expected_cat in examples:
        merchant, category = categorize_transactions_fallback(desc)
        print(f"Desc: {desc[:30]}... -> Merchant: {merchant}, Category: {category}")
        # We just want to ensure it's NOT Uncategorized for known patterns
        if expected_cat != "Uncategorized":
            if category == "Uncategorized":
                print(f"FAILED: {desc} remained Uncategorized")
            else:
                print("OK")

    print("\n--- Testing Process Data Integration ---")
    # minimal df
    df = pd.DataFrame({
        'Date': ['2023-01-01', '2023-01-02'],
        'Description': ['Raast P2P Fund transfer to ALI', '9,372.51 Payment'],
        'Debit': ['5,000', '9,372.51'],
        'Credit': [0, 0]
    })
    mapping = {'Date': 'Date', 'Description': 'Description', 'Debit': 'Debit', 'Credit': 'Credit'}
    
    result, error = process_data(df, mapping, api_key=None) # No API key to force fallback
    
    if error:
        print(f"Process Data Failed: {error}")
        return

    summary, detailed = result
    
    print("\nDetailed Data:")
    print(detailed[['Description', 'Merchant', 'Category', 'Debit']])
    
    # Check values
    assert detailed.iloc[1]['Debit'] == 9372.51
    assert detailed.iloc[0]['Category'] == 'Transfer'
    
    print("\nAll Integration Tests Passed!")

if __name__ == "__main__":
    test_fixes()
