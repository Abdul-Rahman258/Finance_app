import sys
import os

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from data_processor import categorize_transactions_fallback

def test_user_data():
    print("--- Testing User Data Strings ---")
    examples = [
        ("Money Transferred to ABDUR RAHMAN BAIG-XXXXCASH STAN(062487)", "Indrive (JazzCash)", "Transport"),
        ("Money Transferred To SYED SIKANDER ALI A C 1027-XXXX7177 STAN (550471)", "Water Bottle", "Utilities"),
        ("1-Link ATM Cash Withdrawa STAN (547753)-GULBERG BRANCH-KARACHI STAN (547753)", "ATM", "Cash Withdrawal"),
        ("Money Received from ADEEL NAEEM BAIG A C 0025-XXXX1372 STAN (980437)", "Adeel Naeem Baig", "Income") # Fallback might catch "Adeel Naeem Baig" via "Received from"
    ]
    
    for desc, exp_merch, exp_cat in examples:
        merch, cat = categorize_transactions_fallback(desc)
        print(f"Desc: {desc[:30]}... -> Merchant: {merch}, Category: {cat}")
        
        # For Adeel, we just want to ensure it's Income and not Uncategorized
        if "ADEEL" in desc:
            if cat == "Income": print("OK (Income)")
            else: print(f"FAILED Adeel: Got {cat}")
            continue
            
        if merch == exp_merch and cat == exp_cat:
            print("OK")
        else:
            print(f"FAILED: Expected {exp_merch}/{exp_cat}, got {merch}/{cat}")

if __name__ == "__main__":
    test_user_data()
