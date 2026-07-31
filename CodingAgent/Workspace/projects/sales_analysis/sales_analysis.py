import csv
import random
from datetime import datetime, timedelta

PRODUCT_IDS = [f"P{str(i).zfill(3)}" for i in range(1, 21)]
START_DATE = datetime(2023, 1, 1)
END_DATE = datetime(2023, 12, 31)
NUM_ROWS = 500
CSV_FILENAME = "sales_data.csv"


def generate_sales_data(filename: str, num_rows: int) -> None:
    """Generate CSV file with random sales data."""
    date_range = (END_DATE - START_DATE).days

    with open(filename, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Date", "Product_ID", "Quantity", "Price"])

        for _ in range(num_rows):
            random_days = random.randint(0, date_range)
            date = START_DATE + timedelta(days=random_days)
            product_id = random.choice(PRODUCT_IDS)
            quantity = random.randint(1, 100)
            price = round(random.uniform(5.0, 500.0), 2)

            writer.writerow([
                date.strftime("%Y-%m-%d"),
                product_id,
                quantity,
                price
            ])


def calculate_revenue_per_product(filename: str) -> dict:
    """Read CSV and calculate total revenue per Product_ID."""
    revenue = {}

    with open(filename, "r", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            product_id = row["Product_ID"]
            quantity = int(row["Quantity"])
            price = float(row["Price"])
            revenue[product_id] = revenue.get(product_id, 0) + (quantity * price)

    return revenue


def print_top_products(revenue: dict, top_n: int = 3) -> None:
    """Print top N products by revenue."""
    sorted_products = sorted(revenue.items(), key=lambda x: x[1], reverse=True)

    print(f"\nTop {top_n} Most Profitable Products:")
    print("-" * 40)
    for rank, (product_id, total_revenue) in enumerate(sorted_products[:top_n], 1):
        print(f"{rank}. {product_id}: ${total_revenue:,.2f}")


def main():
    print(f"Generating {NUM_ROWS} rows of sales data...")
    generate_sales_data(CSV_FILENAME, NUM_ROWS)
    print(f"Data written to {CSV_FILENAME}")

    print("Calculating revenue per product...")
    revenue = calculate_revenue_per_product(CSV_FILENAME)

    print_top_products(revenue, 3)


if __name__ == "__main__":
    main()