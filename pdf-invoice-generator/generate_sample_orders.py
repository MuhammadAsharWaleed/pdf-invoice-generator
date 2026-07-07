"""
generate_sample_orders.py

Builds a fake "orders export" - the kind of flat CSV you'd get from a POS
system, Shopify order export, or a client's own spreadsheet - with several
line items per invoice, a bit of messiness (inconsistent spacing/casing, a
couple of missing/blank fields), and a mix of customers.

Each invoice has 1-4 line items, since real orders usually work that way -
a customer buys several different products/services in one order.

Delete data/orders.csv and point invoice_generator.py at a real export once
you're working with actual client data.
"""

import random
import csv
from datetime import datetime, timedelta

random.seed(7)

N_INVOICES = 25
START_DATE = datetime(2024, 6, 1)

CUSTOMERS = [
    {"name": "Laura Bennett", "email": "laura.bennett@example.com",
     "address": "482 Wilmot Ave, Austin, TX 73301"},
    {"name": "Marcus Ortiz", "email": "m.ortiz@example.com",
     "address": "17 Baywood St, Denver, CO 80202"},
    {"name": "Priya Nair", "email": "priya.nair@example.com",
     "address": "990 Fernwood Dr, Seattle, WA 98101"},
    {"name": "James O'Connell", "email": "james.oconnell@example.com",
     "address": "56 Harrow Lane, Chicago, IL 60601"},
    {"name": "Sofia Alvarez", "email": "sofia.alvarez@example.com",
     "address": "231 Magnolia Ct, Miami, FL 33101"},
    {"name": "Ben Whitfield", "email": "ben.whitfield@example.com",
     "address": "1420 Cedar Ridge Rd, Portland, OR 97201"},
]

PRODUCTS = [
    ("Website Maintenance - Monthly", 120.00),
    ("Logo Design Package", 350.00),
    ("Social Media Management - Basic", 200.00),
    ("Consulting Session (1 hr)", 90.00),
    ("Custom Product Photography", 275.00),
    ("SEO Audit & Report", 450.00),
    ("Landing Page Build", 600.00),
    ("Email Newsletter Setup", 150.00),
]


def messy(text):
    """Occasionally adds stray whitespace or odd casing, like a real export."""
    r = random.random()
    if r < 0.1:
        return "  " + text + " "
    if r < 0.15:
        return text.upper()
    return text


def main():
    rows = []
    for i in range(1, N_INVOICES + 1):
        invoice_id = f"INV-{1000 + i}"
        customer = random.choice(CUSTOMERS)
        order_date = START_DATE + timedelta(days=random.randint(0, 45))
        n_items = random.randint(1, 4)
        chosen_products = random.sample(PRODUCTS, n_items)

        for product_name, unit_price in chosen_products:
            quantity = random.randint(1, 3)
            row = {
                "InvoiceID": invoice_id,
                "OrderDate": order_date.strftime("%Y-%m-%d"),
                "CustomerName": messy(customer["name"]),
                "CustomerEmail": customer["email"],
                "CustomerAddress": customer["address"],
                "ItemDescription": messy(product_name),
                "Quantity": quantity,
                "UnitPrice": unit_price,
            }
            rows.append(row)

    # a couple of rows with missing quantity/price, to check that
    # the cleaning step in invoice_generator.py actually catches it
    rows[3]["Quantity"] = ""
    rows[10]["UnitPrice"] = ""

    fieldnames = ["InvoiceID", "OrderDate", "CustomerName", "CustomerEmail",
                  "CustomerAddress", "ItemDescription", "Quantity", "UnitPrice"]
    with open("data/orders.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated data/orders.csv with {len(rows)} line items "
          f"across {N_INVOICES} invoices.")


if __name__ == "__main__":
    main()
