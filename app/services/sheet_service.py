import gspread
from oauth2client.service_account import ServiceAccountCredentials
import os
import time
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
JSON_PATH = os.path.join(BASE_DIR, "service_account.json")

# ✅ Cache for faster chatbot responses
CACHE = {
    "rows": None,
    "df": None,
    "last_updated": 0
}

CACHE_TIME = 60   # refresh every 60 sec


def fetch_sheet_rows():
    now = time.time()

    # ✅ Return cached rows if fresh
    if CACHE["rows"] is not None and (now - CACHE["last_updated"] < CACHE_TIME):
        return CACHE["rows"]

    scope = [
        "https://spreadsheets.google.com/feeds",
        "https://www.googleapis.com/auth/drive"
    ]

    creds = ServiceAccountCredentials.from_json_keyfile_name(
        JSON_PATH, scope
    )

    client = gspread.authorize(creds)

    # ✅ Retry logic
    for i in range(3):
        try:
            sheet = client.open_by_key(
                "1hzwFh45-cCNezilTNZSe31P-nAU5OHpGzZOvI7h5i78"
            ).sheet1

            rows = sheet.get_all_records()

            # ✅ save cache
            CACHE["rows"] = rows
            CACHE["last_updated"] = now

            return rows

        except Exception as e:
            print(f"Retry {i+1} due to error:", e)
            time.sleep(2)

    return []


# ✅ NEW: DataFrame support for smart chatbot queries
def fetch_sheet_df():
    now = time.time()

    # ✅ Use cached df
    if CACHE["df"] is not None and (now - CACHE["last_updated"] < CACHE_TIME):
        return CACHE["df"]

    rows = fetch_sheet_rows()

    df = pd.DataFrame(rows)

    if not df.empty:
        df.columns = df.columns.str.strip().str.lower()

        # numeric cleanup
        if "price" in df.columns:
            df["price"] = pd.to_numeric(df["price"], errors="coerce")

        if "stock" in df.columns:
            df["stock"] = pd.to_numeric(df["stock"], errors="coerce")

    CACHE["df"] = df

    return df