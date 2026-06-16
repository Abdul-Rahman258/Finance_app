import gspread
from google.oauth2.service_account import Credentials
import pandas as pd

SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive"
]

import streamlit as st

def connect_to_sheets(credentials_path=None):
    """
    Connects to Google Sheets using the service account credentials.
    Prioritizes st.secrets if available.
    """
    try:
        if credentials_path:
            credentials = Credentials.from_service_account_file(
                credentials_path, scopes=SCOPES
            )
        elif "gcp_service_account" in st.secrets:
            # Create credentials from the secrets dictionary
            creds_dict = dict(st.secrets["gcp_service_account"])
            
            # Fix for Streamlit secrets where \n might be escaped
            if "private_key" in creds_dict:
                pk = creds_dict["private_key"]
                # Replace escaped newlines
                pk = pk.replace("\\n", "\n")
                # Strip quotes if they were included in the string
                pk = pk.strip().strip('"').strip("'")
                creds_dict["private_key"] = pk
                
            credentials = Credentials.from_service_account_info(
                creds_dict, scopes=SCOPES
            )
        else:
            return None

        client = gspread.authorize(credentials)
        return client
    except Exception as e:
        return None

def update_sheet(client, sheet_name, data, ws_name_override=None):
    """
    Updates the specified Google Sheet with the data.
    data: DataFrame OR List of Lists
    ws_name_override: Optional name for the worksheet (e.g., "Aug 2024").
    """
    try:
        # Open the spreadsheet
        try:
            if sheet_name.startswith("https://") or sheet_name.startswith("http://"):
                sh = client.open_by_url(sheet_name)
            else:
                sh = client.open(sheet_name)
        except gspread.SpreadsheetNotFound:
            return f"Spreadsheet '{sheet_name}' not found. Please share it with the bot email."

        # Determine Worksheet Name
        if ws_name_override:
            month_name = ws_name_override
        elif isinstance(data, pd.DataFrame) and 'Month' in data.columns and not data.empty:
            month_name = str(data['Month'].iloc[0])
        else:
            month_name = "Summary"

        # Try to get the worksheet, or create it
        try:
            worksheet = sh.worksheet(month_name)
            # Clear existing content if we are overwriting
            worksheet.clear()
        except gspread.WorksheetNotFound:
            worksheet = sh.add_worksheet(title=month_name, rows=100, cols=20)

        # Prepare Data
        if isinstance(data, pd.DataFrame):
            final_data = [data.columns.values.tolist()] + data.astype(str).values.tolist()
        else:
            # Assume it's already a list of lists
            final_data = data
            
        worksheet.update(final_data)
        
        return f"Successfully updated worksheet '{month_name}' in '{sheet_name}'."

    except Exception as e:
        return f"Error updating sheet: {e}"
