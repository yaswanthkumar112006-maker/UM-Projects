"""Step 1: Look at the raw CSV file and check for any data problems."""

from pathlib import Path
import pandas as pd

DATA_FILE = Path(__file__).parent / "data" / "nassau_candy.csv"

# Load the CSV file into a table (DataFrame)
df = pd.read_csv(DATA_FILE)

print("=== 1. Basic Size & Columns ===")
print(f"Total rows: {len(df)}")
print(f"Total columns: {len(df.columns)}")
print("\nColumn types:")
print(df.dtypes)

print("\n=== 2. Check Dates (DD-MM-YYYY format) ===")
order_dates = pd.to_datetime(df["Order Date"], format="%d-%m-%Y", errors="coerce")
ship_dates = pd.to_datetime(df["Ship Date"], format="%d-%m-%Y", errors="coerce")

print("Bad Order Dates:", order_dates.isna().sum())
print("Bad Ship Dates:", ship_dates.isna().sum())
print("First Order Date:", order_dates.min().date())
print("Last Order Date:", order_dates.max().date())
print("First Ship Date:", ship_dates.min().date())
print("Last Ship Date:", ship_dates.max().date())

days_taken = (ship_dates - order_dates).dt.days
print("Orders where Ship Date is before Order Date:", (days_taken < 0).sum())
print(f"Shortest shipping time: {days_taken.min()} days")
print(f"Longest shipping time: {days_taken.max()} days")

print("\n=== 3. Missing Values & Duplicates ===")
print("Empty cells per column:")
print(df.isna().sum())
print("\nDuplicate Row IDs:", df["Row ID"].duplicated().sum())
print("Full duplicate rows:", df.duplicated().sum())
print("Unique Order IDs:", df["Order ID"].nunique())

print("\n=== 4. Countries, Regions & Ship Modes ===")
for col in ["Country/Region", "Region", "Ship Mode", "Division"]:
    print(f"\n{col}:")
    print(df[col].value_counts(dropna=False))

print("\n=== 5. All Product Names ===")
print(df["Product Name"].value_counts(dropna=False))
