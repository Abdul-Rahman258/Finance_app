import sys
import os
import pandas as pd

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from data_processor import categorize_transactions_fallback

def test_tax_categorization():
    print("--- Testing Tax Categorization ---")
    examples = [
        ("Withholding Tax on Cash Withdrawal", "FBR/Bank", "Tax"),
        ("Govt WHT", "FBR/Bank", "Tax"),
        ("Monthly Account Charges", "Bank Charges", "Fees & Charges"),
        ("SMS Alert Fee", "Bank Charges", "Fees & Charges"),
        ("Unknown Transaction", "Unknown", "Uncategorized")
    ]
    
    for desc, exp_merch, exp_cat in examples:
        merch, cat = categorize_transactions_fallback(desc)
        print(f"Desc: {desc} -> Merchant: {merch}, Category: {cat}")
        if merch == exp_merch and cat == exp_cat:
            print("OK")
        else:
            print(f"FAILED: Expected {exp_merch}/{exp_cat}, got {merch}/{cat}")

if __name__ == "__main__":
    test_tax_categorization()
