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
                        # Simple parsing: GEMINI_API_KEY = "xyz"
                        parts = line.split('=')
                        if len(parts) == 2:
                            return parts[1].strip().strip('"').strip("'")
    except Exception as e:
        print(f"Error loading secrets: {e}")
    return os.environ.get("GEMINI_API_KEY")

def test_categorization():
    api_key = load_api_key()
    if not api_key:
        print("Skipping AI test: No API Key found.")
        return

    descriptions = [
        "POS 1234 K-ELECTRIC BILL",
        "DARAZ.PK ORDER 555",
        "FOODPANDA KARACHI",
        "IBFT TRANSFER TO ALI",
        "ATM WITHDRAWAL HBL",
        "IMTIAZ SUPER MARKET",
        "CAREEM RIDE 123"
    ]
    
    # Mock genai
    class MockResponse:
        @property
        def text(self):
            return """
            ```json
            {
                "POS 1234 K-ELECTRIC BILL": {"Merchant": "K-Electric", "Category": "Utilities"},
                "DARAZ.PK ORDER 555": {"Merchant": "Daraz", "Category": "Shopping"},
                "FOODPANDA KARACHI": {"Merchant": "Foodpanda", "Category": "Food"},
                "IBFT TRANSFER TO ALI": {"Merchant": "Ali", "Category": "Transfer"},
                "ATM WITHDRAWAL HBL": {"Merchant": "HBL ATM", "Category": "Cash Withdrawal"},
                "IMTIAZ SUPER MARKET": {"Merchant": "Imtiaz Super Market", "Category": "Groceries"},
                "CAREEM RIDE 123": {"Merchant": "Careem", "Category": "Transport"}
            }
            ```
            """

    class MockModel:
        def generate_content(self, prompt):
            return MockResponse()

    # Monkeypatch
    import google.generativeai as genai
    original_model = genai.GenerativeModel
    genai.GenerativeModel = lambda name: MockModel()

    print("Testing categorization with descriptions:", descriptions)
    
    # We still need a dummy key to pass the check
    if not api_key: api_key = "dummy_key"
    
    mapping = categorize_transactions_ai(descriptions, api_key)
    
    print("\nResults:")
    print(json.dumps(mapping, indent=2))
    
    # Basic assertions
    assert "K-ELECTRIC" in mapping.get("POS 1234 K-ELECTRIC BILL", {}).get("Merchant", "").upper()
    assert "UTILITIES" in mapping.get("POS 1234 K-ELECTRIC BILL", {}).get("Category", "").upper()
    assert "FOODPANDA" in mapping.get("FOODPANDA KARACHI", {}).get("Merchant", "").upper()
    
    print("\nTest Passed!")

if __name__ == "__main__":
    test_categorization()
