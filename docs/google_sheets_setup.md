# Google Sheets API Setup Guide

To allow the Python app to update your Google Sheet, you need to create a "Service Account" and get a `credentials.json` file.

## Step 1: Create a Project in Google Cloud Console
1.  Go to the [Google Cloud Console](https://console.cloud.google.com/).
2.  Click on the project dropdown at the top left and select **"New Project"**.
3.  Name it something like "Finance App" and click **Create**.

## Step 2: Enable APIs
1.  In the left sidebar, go to **APIs & Services > Library**.
2.  Search for **"Google Sheets API"** and click **Enable**.
3.  Go back to the Library, search for **"Google Drive API"**, and click **Enable** (this is needed to find the spreadsheet).

## Step 3: Create Credentials
1.  Go to **APIs & Services > Credentials**.
2.  Click **+ CREATE CREDENTIALS** and select **Service Account**.
3.  **Service account details**:
    - Name: `finance-app-bot`
    - Click **Create and Continue**.
4.  **Grant this service account access to project**:
    - Role: Select **Editor** (Basic > Editor).
    - Click **Continue** and then **Done**.

## Step 4: Download JSON Key
1.  In the Credentials list, find the Service Account you just created (it looks like an email address, e.g., `finance-app-bot@...`).
2.  Click the **Pencil icon** (Edit) or click on the email address.
3.  Go to the **Keys** tab.
4.  Click **Add Key > Create new key**.
5.  Select **JSON** and click **Create**.
6.  A file will automatically download. **Rename this file to `credentials.json`**.
7.  **Move this file** to your project folder: `C:\Users\email\Desktop\Python_AL\Finance_app\credentials.json`.

## Step 5: Share your Google Sheet
1.  Open the `credentials.json` file with a text editor (Notepad).
2.  Find the `"client_email"` field (e.g., `finance-app-bot@project-id.iam.gserviceaccount.com`).
3.  Copy that email address.
4.  Open your **Google Sheet** in your browser.
5.  Click the **Share** button in the top right.
6.  Paste the email address and give it **Editor** access.
7.  Click **Send** (uncheck "Notify people" if you want).

Now the app can read and write to that sheet!
