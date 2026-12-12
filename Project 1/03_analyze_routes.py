"""Step 3: Calculate route KPIs, find slow bottlenecks, and compare ship modes."""

from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).parent
CLEAN_FILE = BASE_DIR / "data" / "cleaned_shipments.csv"
OUT_DIR = BASE_DIR / "output"
OUT_DIR.mkdir(exist_ok=True)


def summarize_routes(df: pd.DataFrame, group_col: str, delay_limit: float) -> pd.DataFrame:
    """Group shipments by route and calculate speed, volume, delays, and score."""
    work = df.copy()
    work["Is Delayed"] = work["Shipping Lead Time"] > delay_limit

    summary = (
        work.groupby(group_col, as_index=False)
        .agg(
            Total_Shipments=("Row ID", "count"),
            Average_Lead_Time=("Shipping Lead Time", "mean"),
            Lead_Time_Variability=("Shipping Lead Time", "std"),
            Min_Lead_Time=("Shipping Lead Time", "min"),
            Max_Lead_Time=("Shipping Lead Time", "max"),
            Delayed_Orders=("Is Delayed", "sum"),
            Total_Sales=("Sales", "sum"),
            Total_Gross_Profit=("Gross Profit", "sum"),
        )
    )

    # Single-order routes have no spread, so replace blank std with 0
    summary["Lead_Time_Variability"] = summary["Lead_Time_Variability"].fillna(0)
    summary["Delay_Frequency_Pct"] = (summary["Delayed_Orders"] / summary["Total_Shipments"]) * 100

    # Score from 0 (slowest) to 100 (fastest)
    fastest = summary["Average_Lead_Time"].min()
    slowest = summary["Average_Lead_Time"].max()
    if slowest > fastest:
        summary["Route_Efficiency_Score"] = (
            (slowest - summary["Average_Lead_Time"]) / (slowest - fastest)
        ) * 100
    else:
        summary["Route_Efficiency_Score"] = 100.0

    # Round numbers so tables are easy to read
    cols_to_round = [
        "Average_Lead_Time",
        "Lead_Time_Variability",
        "Delay_Frequency_Pct",
        "Route_Efficiency_Score",
        "Total_Sales",
        "Total_Gross_Profit",
    ]
    summary[cols_to_round] = summary[cols_to_round].round(2)

    # Fastest routes at the top
    return summary.sort_values(
        by=["Average_Lead_Time", "Total_Shipments"], ascending=[True, False]
    ).reset_index(drop=True)


def find_bottlenecks(df: pd.DataFrame, group_col: str, delay_limit: float) -> pd.DataFrame:
    """Summarize locations and mark places with high volume and slow shipping."""
    work = df.copy()
    work["Is Delayed"] = work["Shipping Lead Time"] > delay_limit

    geo = (
        work.groupby(group_col, as_index=False)
        .agg(
            Total_Shipments=("Row ID", "count"),
            Average_Lead_Time=("Shipping Lead Time", "mean"),
            Lead_Time_Variability=("Shipping Lead Time", "std"),
            Delay_Frequency_Pct=("Is Delayed", "mean"),
            Total_Sales=("Sales", "sum"),
            Total_Gross_Profit=("Gross Profit", "sum"),
        )
    )
    geo["Lead_Time_Variability"] = geo["Lead_Time_Variability"].fillna(0)
    geo["Delay_Frequency_Pct"] = geo["Delay_Frequency_Pct"] * 100

    # A place is a bottleneck if its volume AND wait time are both above average
    avg_volume = geo["Total_Shipments"].mean()
    avg_days = geo["Average_Lead_Time"].mean()
    geo["Is_Bottleneck"] = (geo["Total_Shipments"] >= avg_volume) & (geo["Average_Lead_Time"] > avg_days)

    cols_to_round = [
        "Average_Lead_Time",
        "Lead_Time_Variability",
        "Delay_Frequency_Pct",
        "Total_Sales",
        "Total_Gross_Profit",
    ]
    geo[cols_to_round] = geo[cols_to_round].round(2)
    return geo.sort_values(by="Average_Lead_Time", ascending=False).reset_index(drop=True)


def compare_ship_modes(df: pd.DataFrame, delay_limit: float) -> pd.DataFrame:
    """Compare shipping methods by speed, cost, sales, and profit."""
    work = df.copy()
    work["Is Delayed"] = work["Shipping Lead Time"] > delay_limit

    modes = (
        work.groupby("Ship Mode", as_index=False)
        .agg(
            Total_Shipments=("Row ID", "count"),
            Average_Lead_Time=("Shipping Lead Time", "mean"),
            Lead_Time_Variability=("Shipping Lead Time", "std"),
            Delay_Frequency_Pct=("Is Delayed", "mean"),
            Total_Sales=("Sales", "sum"),
            Total_Cost=("Cost", "sum"),
            Total_Gross_Profit=("Gross Profit", "sum"),
        )
    )
    modes["Delay_Frequency_Pct"] = modes["Delay_Frequency_Pct"] * 100
    modes["Avg_Profit_Per_Shipment"] = modes["Total_Gross_Profit"] / modes["Total_Shipments"]

    cols_to_round = [
        "Average_Lead_Time",
        "Lead_Time_Variability",
        "Delay_Frequency_Pct",
        "Total_Sales",
        "Total_Cost",
        "Total_Gross_Profit",
        "Avg_Profit_Per_Shipment",
    ]
    modes[cols_to_round] = modes[cols_to_round].round(2)
    return modes.sort_values(by="Average_Lead_Time", ascending=True).reset_index(drop=True)


def main() -> None:
    df = pd.read_csv(CLEAN_FILE)

    # Use the middle (median) shipping time as our cutoff for "delayed" orders
    delay_limit = float(df["Shipping Lead Time"].median())
    print(f"Total cleaned shipments: {len(df)}")
    print(f"Overall average lead time: {df['Shipping Lead Time'].mean():.2f} days")
    print(f"Delay cutoff used (median): > {delay_limit:.0f} days")

    # 1. Route tables (Factory -> State and Factory -> Region)
    route_state = summarize_routes(df, "Route State", delay_limit)
    route_region = summarize_routes(df, "Route Region", delay_limit)

    route_state.to_csv(OUT_DIR / "route_state_summary.csv", index=False)
    route_region.to_csv(OUT_DIR / "route_region_summary.csv", index=False)

    # Filter routes with at least 10 orders so one-off orders do not skew top/bottom lists
    active_routes = route_state[route_state["Total_Shipments"] >= 10]
    top_10 = active_routes.head(10)
    bottom_10 = active_routes.tail(10).sort_values(by="Average_Lead_Time", ascending=False)

    top_10.to_csv(OUT_DIR / "top_10_fastest_routes.csv", index=False)
    bottom_10.to_csv(OUT_DIR / "bottom_10_slowest_routes.csv", index=False)

    print("\n=== Top 10 Fastest Routes (min 10 shipments) ===")
    print(top_10[["Route State", "Total_Shipments", "Average_Lead_Time", "Delay_Frequency_Pct", "Route_Efficiency_Score"]].to_string(index=False))

    print("\n=== Bottom 10 Slowest Routes (min 10 shipments) ===")
    print(bottom_10[["Route State", "Total_Shipments", "Average_Lead_Time", "Delay_Frequency_Pct", "Route_Efficiency_Score"]].to_string(index=False))

    # 2. Geographic bottlenecks
    region_summary = find_bottlenecks(df, "Region", delay_limit)
    state_bottlenecks = find_bottlenecks(df, "State/Province", delay_limit)

    region_summary.to_csv(OUT_DIR / "region_summary.csv", index=False)
    state_bottlenecks.to_csv(OUT_DIR / "state_bottlenecks.csv", index=False)

    print("\n=== Region Summary ===")
    print(region_summary.to_string(index=False))

    print("\n=== Top Bottleneck States (High Volume + Slow Shipping) ===")
    flagged_states = state_bottlenecks[state_bottlenecks["Is_Bottleneck"]]
    print(flagged_states[["State/Province", "Total_Shipments", "Average_Lead_Time", "Delay_Frequency_Pct"]].to_string(index=False))

    # 3. Ship Mode comparison
    ship_modes = compare_ship_modes(df, delay_limit)
    ship_modes.to_csv(OUT_DIR / "ship_mode_summary.csv", index=False)

    print("\n=== Ship Mode Comparison ===")
    print(ship_modes.to_string(index=False))
    print(f"\nAll output tables saved inside: {OUT_DIR}")


if __name__ == "__main__":
    main()
