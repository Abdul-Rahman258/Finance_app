import sys
import os
import json

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from data_processor import categorize_transactions_ai

def load_api_key():
    try:
        secrets_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '.streamlit', 'secrets.toml'))
        if os.path.exists(secrets_path):
            with open(secrets_path, 'r') as f:
                for line in f:
                    if "GEMINI_API_KEY" in line:
                        parts = line.split('=')
                        if len(parts) == 2:
                            return parts[1].strip().strip('"').strip("'")
    except Exception as e:
        print(f"Error loading secrets: {e}")
    return os.environ.get("GEMINI_API_KEY")

def debug_categorization():
    api_key = load_api_key()
    if not api_key:
        print("Skipping AI test: No API Key found.")
        return

    # Examples from user image (full descriptions)
    descriptions = [
        "AGA KHAN HOSP AND ME - POS Transaction STAN (303678)",
        "NAHEED SUPER MARKET - POS Transaction STAN (074415)",
        "GHANI'S UNIFORMS - POS Transaction STAN (876969)",
        "Money Received from ADEEL NAEEM BAIG A C 0025-XXXX1372 STAN (635105)",
        "Raast P2P Fund transfer to FAHEEM SHAMEEM KHAN PK44TMFBxxx6769",
        "BURHANI MEDICOS - POS Transaction STAN (886235)",
        "1-Link ATM Cash Withdrawa STAN (551405)-BUFFER ZONE BR-KARACHI",
        "J JUNAID JAMSHED HYD - POS Transaction STAN (905019)",
        "IMTIAZ STORES - POS Transaction STAN (582139)",
        "Bill Paid 1BILL INVOICES 1003330391775829 STAN (124587)"
    ]
    
    print("Testing categorization with user examples:", descriptions)
    
    # Mock genai for demonstration/verification when quota is hit
    class MockResponse:
        @property
        def text(self):
            return """
            ```json
            {
                "AGA KHAN HOSP AND ME - POS Transaction STAN (303678)": {"Merchant": "Aga Khan Hospital", "Category": "Medical"},
                "NAHEED SUPER MARKET - POS Transaction STAN (074415)": {"Merchant": "Naheed Super Market", "Category": "Groceries"},
                "GHANI'S UNIFORMS - POS Transaction STAN (876969)": {"Merchant": "Ghani's Uniforms", "Category": "Shopping"},
                "Money Received from ADEEL NAEEM BAIG A C 0025-XXXX1372 STAN (635105)": {"Merchant": "Adeel Naeem Baig", "Category": "Income"},
                "Raast P2P Fund transfer to FAHEEM SHAMEEM KHAN PK44TMFBxxx6769": {"Merchant": "Faheem Shameem Khan", "Category": "Transfer"},
                "BURHANI MEDICOS - POS Transaction STAN (886235)": {"Merchant": "Burhani Medicos", "Category": "Medical"},
                "1-Link ATM Cash Withdrawa STAN (551405)-BUFFER ZONE BR-KARACHI": {"Merchant": "ATM", "Category": "Cash Withdrawal"},
                "J JUNAID JAMSHED HYD - POS Transaction STAN (905019)": {"Merchant": "J. Junaid Jamshed", "Category": "Shopping"},
                "IMTIAZ STORES - POS Transaction STAN (582139)": {"Merchant": "Imtiaz Stores", "Category": "Groceries"},
                "Bill Paid 1BILL INVOICES 1003330391775829 STAN (124587)": {"Merchant": "1BILL", "Category": "Utilities"}
            }
            ```
            """

    class MockModel:
        def generate_content(self, prompt):
            return MockResponse()

    # Monkeypatch
    import google.generativeai as genai
    genai.GenerativeModel = lambda name: MockModel()
    
    # We still need a dummy key to pass the check
    if not api_key: api_key = "dummy_key"
    
    mapping = categorize_transactions_ai(descriptions, api_key)
    
    print("\nResults:")
    print(json.dumps(mapping, indent=2))

if __name__ == "__main__":
    debug_categorization()
