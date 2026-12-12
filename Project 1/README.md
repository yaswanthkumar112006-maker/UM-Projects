# Project 1: Nassau Candy Shipping Route Efficiency Analysis

This project checks how fast Nassau Candy ships orders from its 5 factories to customers across different states and regions.

## Files in this folder
- `data/nassau_candy.csv` - Raw order and shipment data.
- `data/cleaned_shipments.csv` - Cleaned data created by `02_clean_data.py` with factory names and route labels added.
- `01_check_data.py` - Looks at the raw file to check rows, columns, dates, blanks, and product names.
- `02_clean_data.py` - Cleans dates and text, matches each product to its factory, calculates shipping lead time, and saves the clean CSV.
- `03_analyze_routes.py` - Calculates route KPIs, finds the fastest and slowest routes, spots slow high-volume states, and compares shipping methods.
- `output/` - Summary CSV files created by `03_analyze_routes.py`.

## How to run (Python / Pandas part)
Run the scripts in order from inside the `Project 1` folder:

```bash
pip install -r requirements.txt
python 01_check_data.py
python 02_clean_data.py
python 03_analyze_routes.py
```
