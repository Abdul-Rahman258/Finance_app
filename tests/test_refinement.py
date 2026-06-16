import sys
import os
import pandas as pd
import io

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'src')))

from data_processor import categorize_transactions_fallback, get_specific_cells

def test_refinement():
    print("--- Testing Custom Categorization Overrides ---")
    examples = [
        ("Money Transferred to ABDUR RAHMAN BAIG-XXXXCASH STAN(477848)", "Indrive (JazzCash)", "Transport"),
        ("Money Transferred To SYED SIKANDER ALI A C 1027-XXXX7177 STAN (550471)", "Water Bottle", "Utilities")
    ]
    
    for desc, exp_merch, exp_cat in examples:
        merch, cat = categorize_transactions_fallback(desc)
        print(f"Desc: {desc[:30]}... -> Merchant: {merch}, Category: {cat}")
        if merch == exp_merch and cat == exp_cat:
            print("OK")
        else:
            print(f"FAILED: Expected {exp_merch}/{exp_cat}, got {merch}/{cat}")

    print("\n--- Testing Cell Extraction ---")
    # Create a dummy excel file in memory
    # Row 0: Metadata
    # Row 1: Opening Balance | 10000
    # Row 2: Closing Balance | 5000
    data = [
        ["Metadata", "Value"],
        ["Opening Balance", 10000],
        ["Closing Balance", 5000]
    ]
    df = pd.DataFrame(data)
    
    # Save to bytes
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, header=False)
    output.seek(0)
    
    # Test extraction
    # B2 (row 1, col 1) -> 10000
    # B3 (row 2, col 1) -> 5000
    cells = {'Opening': 'B2', 'Closing': 'B3'}
    results = get_specific_cells(output, cells)
    
    print("Extracted Cells:", results)
    
    assert results['Opening'] == 10000
    assert results['Closing'] == 5000
    print("Cell extraction passed!")

if __name__ == "__main__":
    test_refinement()
