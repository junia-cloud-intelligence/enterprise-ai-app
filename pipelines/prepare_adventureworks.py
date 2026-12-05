
"""
Prepare a reproducible AdventureWorks 2019 dataset.

Source:
https://github.com/olafusimichael/AdventureWorksCSV

Original source: Microsoft AdventureWorks sample database.

The output order_id represents SalesOrderDetailID (sales-line key).
Revenue = quantity * unit price, before discounts, tax and freight.
"""

from pathlib import Path
from urllib.parse import quote
from urllib.request import urlopen
import io
import pandas as pd


BASE = "https://raw.githubusercontent.com/olafusimichael/AdventureWorksCSV/main/"
LIMIT = 500


def load(name, columns):
    """Download and load an AdventureWorks CSV file."""

    with urlopen(BASE + quote(name), timeout=120) as response:
        raw = response.read()

    for encoding in ("utf-8-sig", "utf-16", "cp1252"):
        try:
            text = raw.decode(encoding)
            frame = pd.read_csv(
                io.StringIO(text),
                usecols=columns
            )

            print(f"Downloaded {name}: {len(frame):,} rows", flush=True)

            return frame

        except (UnicodeError, ValueError):
            continue

    raise ValueError(f"Cannot parse expected columns in {name}")


def transform(details, headers, products, subs, cats, territories, limit=LIMIT):
    """Join, clean, validate and transform AdventureWorks data."""

    products = products.rename(columns={"Name": "product"})
    cats = cats.rename(columns={"Name": "category"})
    territories = territories.rename(columns={"Name": "region"})

    # Join the six source tables
    result = (
        details
        .merge(headers, on="SalesOrderID", validate="many_to_one")
        .merge(products, on="ProductID", validate="many_to_one")
        .merge(subs, on="ProductSubcategoryID", validate="many_to_one")
        .merge(cats, on="ProductCategoryID", validate="many_to_one")
        .merge(territories, on="TerritoryID", validate="many_to_one")
    )

    # Rename columns to match our application schema
    result = result.rename(
        columns={
            "SalesOrderDetailID": "order_id",
            "OrderDate": "order_date",
            "OrderQty": "quantity",
            "UnitPrice": "unit_price"
        }
    )

    columns = [
        "order_id",
        "order_date",
        "product",
        "category",
        "quantity",
        "unit_price",
        "region"
    ]

    # Remove missing values
    result = result[columns].dropna().copy()

    # Standardize data types
    result["order_date"] = pd.to_datetime(
        result["order_date"],
        format="mixed",
        errors="raise"
    ).dt.strftime("%Y-%m-%d")

    result["unit_price"] = pd.to_numeric(
        result["unit_price"],
        errors="raise"
    ).round(2)

    result["quantity"] = pd.to_numeric(
        result["quantity"],
        errors="raise"
    ).astype(int)

    result["order_id"] = pd.to_numeric(
        result["order_id"],
        errors="raise"
    ).astype(int)

    # Validate unique sales-line identifiers
    if result["order_id"].duplicated().any():
        raise ValueError("Duplicate sales-line IDs detected")

    # Filter invalid records
    result = result[
        (result["quantity"] > 0)
        & (result["unit_price"] >= 0)
        & (result["order_id"] > 0)
    ]

    if len(result) < limit:
        raise ValueError(
            f"Only {len(result)} eligible lines, expected at least {limit}"
        )

    # Create a reproducible sample
    return (
        result.sample(n=limit, random_state=42)
        .sort_values("order_id")
        .reset_index(drop=True)
    )


def main():

    result = transform(

        load(
            "Sales SalesOrderDetail.csv",
            [
                "SalesOrderID",
                "SalesOrderDetailID",
                "OrderQty",
                "ProductID",
                "UnitPrice"
            ]
        ),

        load(
            "Sales SalesOrderHeader.csv",
            ["SalesOrderID", "OrderDate", "TerritoryID"]
        ),

        load(
            "Production Product.csv",
            ["ProductID", "Name", "ProductSubcategoryID"]
        ),

        load(
            "Production ProductSubcategory.csv",
            ["ProductSubcategoryID", "ProductCategoryID"]
        ),

        load(
            "Production ProductCategory.csv",
            ["ProductCategoryID", "Name"]
        ),

        load(
            "Sales SalesTerritory.csv",
            ["TerritoryID", "Name"]
        )
    )

    # Output location
    dest = (
        Path(__file__).resolve().parents[1]
        / "data"
        / "adventureworks-sales.csv"
    )

    dest.parent.mkdir(parents=True, exist_ok=True)

    # Export the transformed dataset
    result.to_csv(
        dest,
        index=False,
        float_format="%.2f"
    )

    # Display dataset statistics
    print("\n" + "=" * 60)
    print("AdventureWorks dataset prepared successfully")
    print("=" * 60)

    print(f"Output file: {dest}")
    print(f"Sales lines: {len(result):,}")
    print(f"Unique products: {result['product'].nunique()}")
    print(f"Product categories: {result['category'].nunique()}")
    print(f"Sales territories: {result['region'].nunique()}")
    print(f"Start date: {result['order_date'].min()}")
    print(f"End date: {result['order_date'].max()}")
    print(f"Duplicate IDs: {result['order_id'].duplicated().sum()}")
    print(f"Missing values: {result.isna().sum().sum()}")

    print("=" * 60)
    print("Revenue = quantity * unit price, before discounts.")
    print("order_id represents the unique sales-line ID.")
    print("=" * 60)


if __name__ == "__main__":
    main()
