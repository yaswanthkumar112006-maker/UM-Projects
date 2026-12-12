"""Step 2: Clean the raw data and add factory and route columns."""

from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).parent
RAW_FILE = BASE_DIR / "data" / "nassau_candy.csv"
CLEAN_FILE = BASE_DIR / "data" / "cleaned_shipments.csv"

# Which factory makes each product (from project table)
PRODUCT_TO_FACTORY = {
    "Wonka Bar - Nutty Crunch Surprise": "Lot's O' Nuts",
    "Wonka Bar - Fudge Mallows": "Lot's O' Nuts",
    "Wonka Bar -Scrumdiddlyumptious": "Lot's O' Nuts",
    "Wonka Bar - Milk Chocolate": "Wicked Choccy's",
    "Wonka Bar - Triple Dazzle Caramel": "Wicked Choccy's",
    "Laffy Taffy": "Sugar Shack",
    "SweeTARTS": "Sugar Shack",
    "Nerds": "Sugar Shack",
    "Fun Dip": "Sugar Shack",
    "Fizzy Lifting Drinks": "Sugar Shack",
    "Everlasting Gobstopper": "Secret Factory",
    "Hair Toffee": "The Other Factory",
    "Lickable Wallpaper": "Secret Factory",
    "Wonka Gum": "Secret Factory",
    "Kazookles": "The Other Factory",
}

# Exact map coordinates for each factory
FACTORY_LOCATION = {
    "Lot's O' Nuts": (32.881893, -111.768036),
    "Wicked Choccy's": (32.076176, -81.088371),
    "Sugar Shack": (48.11914, -96.18115),
    "Secret Factory": (41.446333, -90.565487),
    "The Other Factory": (35.1175, -89.971107),
}


def clean_shipments(raw_path: Path, output_path: Path) -> pd.DataFrame:
    """Read raw CSV, remove bad rows, add factory/route info, and save."""
    # Keep Postal Code as text so leading zeros are not lost
    df = pd.read_csv(raw_path, dtype={"Postal Code": str})
    start_rows = len(df)

    # Remove extra spaces at the start or end of text columns
    text_columns = [
        "Order ID",
        "Ship Mode",
        "Country/Region",
        "City",
        "State/Province",
        "Postal Code",
        "Division",
        "Region",
        "Product ID",
        "Product Name",
    ]
    for col in text_columns:
        df[col] = df[col].astype(str).str.strip()

    # Make sure city, state, and region names have clean spacing
    for col in ["Country/Region", "Region", "State/Province", "City"]:
        df[col] = df[col].str.replace(r"\s+", " ", regex=True)

    # Change Order Date and Ship Date from text into real dates (DD-MM-YYYY)
    df["Order Date"] = pd.to_datetime(df["Order Date"], format="%d-%m-%Y", errors="coerce")
    df["Ship Date"] = pd.to_datetime(df["Ship Date"], format="%d-%m-%Y", errors="coerce")

    # Drop any row missing a date or shipment info
    df = df.dropna(subset=["Order Date", "Ship Date", "Ship Mode", "State/Province", "Region"])

    # Calculate how many days it took to ship each order
    df["Shipping Lead Time"] = (df["Ship Date"] - df["Order Date"]).dt.days

    # Keep only valid shipments (lead time cannot be negative)
    df = df[df["Shipping Lead Time"] >= 0].copy()

    # Match each product to the factory that makes it
    df["Factory"] = df["Product Name"].map(PRODUCT_TO_FACTORY)
    missing_factories = df["Factory"].isna().sum()
    if missing_factories > 0:
        print(f"Warning: {missing_factories} rows have an unknown product name.")

    # Add factory latitude and longitude for mapping later
    df["Factory Latitude"] = df["Factory"].map(lambda name: FACTORY_LOCATION[name][0] if name in FACTORY_LOCATION else None)
    df["Factory Longitude"] = df["Factory"].map(lambda name: FACTORY_LOCATION[name][1] if name in FACTORY_LOCATION else None)

    # Build simple route names so we can group and compare routes
    df["Route State"] = df["Factory"] + " -> " + df["State/Province"]
    df["Route Region"] = df["Factory"] + " -> " + df["Region"]

    # Save cleaned table
    df.to_csv(output_path, index=False)

    removed_rows = start_rows - len(df)
    print(f"Rows read: {start_rows}")
    print(f"Rows removed: {removed_rows}")
    print(f"Rows saved: {len(df)}")
    print(f"Saved clean file to: {output_path}")
    return df


if __name__ == "__main__":
    clean_shipments(RAW_FILE, CLEAN_FILE)
