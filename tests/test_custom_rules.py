import sys
import os

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from data_processor import categorize_transactions_fallback

def test_custom_rules():
    print("--- Testing New Custom Rules ---")
    examples = [
        ("Bill Paid 1BILL INVOICES 100333...", "SMIT", "Education"),
        ("Money Received from HAFSA...", "Phopho", "Transfer"),
        ("Raast P2P Fund transfer to MIRZA NAEEM...", "Raeed", "Transfer"),
        ("Money Received from ADEEL NAEEM BAIG...", "Baba", "Income"),
        ("1-Link ATM Cash Withdrawa...", "ATM", "Cash Withdrawal"),
        ("MISHANZ (IMAM HOSPITA...", "Imam Hospital", "Medical")
    ]
    
    for desc, exp_merch, exp_cat in examples:
        merch, cat = categorize_transactions_fallback(desc)
        print(f"Desc: {desc[:30]}... -> Merchant: {merch}, Category: {cat}")
        if merch == exp_merch and cat == exp_cat:
            print("OK")
        else:
            print(f"FAILED: Expected {exp_merch}/{exp_cat}, got {merch}/{cat}")

if __name__ == "__main__":
    test_custom_rules()
