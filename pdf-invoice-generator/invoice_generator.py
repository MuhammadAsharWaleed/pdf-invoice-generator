"""
invoice_generator.py
PDF Invoice Generator

What it does:

  1. Reads a flat CSV of order line items (one row per product/service
     sold, grouped by InvoiceID) - the kind of export you'd get from a POS
     system, e-commerce store, or a client's own order spreadsheet.
  2. Cleans it up: trims stray whitespace, fixes number fields, and drops
     (while reporting) any line item missing something essential, instead
     of silently generating a broken invoice.
  3. Groups line items by invoice, calculates subtotal, tax, and total per
     invoice.
  4. Generates one PDF invoice per InvoiceID, with company logo, business
     details, an itemized table, and totals - using ReportLab.
  5. Batch-runs the whole thing and prints a summary: how many invoices
     were generated, total invoiced amount, and anything skipped.

All the business details (company name, tax rate, logo, payment terms)
live in config.py - the only file you should need to touch to rebrand
this for a different business.

Run it with: python invoice_generator.py
"""

import os
import pandas as pd
from datetime import datetime, timedelta

from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_RIGHT
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
)

import config

ORDERS_FILE = "data/orders.csv"
INVOICE_OUTPUT_DIR = "output/invoices"
DUE_DAYS = 15  # how many days after the order date payment is due


# ---------------------------------------------------------------------------
# Data loading and cleaning
# ---------------------------------------------------------------------------
def load_orders(path):
    print(f"Loading orders from {path} ...")
    df = pd.read_csv(path)
    print(f"  -> {len(df)} line items loaded across {df['InvoiceID'].nunique()} invoices")
    return df


def clean_orders(df):
    """
    Cleans the raw line items. Anything missing a quantity, price, or
    description can't go on an invoice, so those rows get dropped - but
    counted and reported rather than vanishing quietly.
    """
    df = df.copy()

    for col in ["CustomerName", "CustomerEmail", "CustomerAddress", "ItemDescription"]:
        df[col] = df[col].astype(str).str.strip()
        df[col] = df[col].replace({"nan": None, "": None})

    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
    df["UnitPrice"] = pd.to_numeric(df["UnitPrice"], errors="coerce")
    df["OrderDate"] = pd.to_datetime(df["OrderDate"], errors="coerce")

    essential = ["InvoiceID", "CustomerName", "ItemDescription", "Quantity", "UnitPrice", "OrderDate"]
    before = len(df)
    bad_rows = df[df[essential].isna().any(axis=1)]
    df = df.dropna(subset=essential)
    after = len(df)

    if before - after:
        print(f"  -> Skipped {before - after} line item(s) missing required fields:")
        for _, row in bad_rows.iterrows():
            print(f"       InvoiceID={row.get('InvoiceID')}, ItemDescription={row.get('ItemDescription')}")

    # quantities/prices need to be positive to make sense on an invoice
    invalid_amounts = (df["Quantity"] <= 0) | (df["UnitPrice"] < 0)
    if invalid_amounts.any():
        print(f"  -> Dropping {invalid_amounts.sum()} line item(s) with invalid quantity/price")
        df = df[~invalid_amounts]

    return df.reset_index(drop=True)


# ---------------------------------------------------------------------------
# Invoice math
# ---------------------------------------------------------------------------
def build_invoice_records(df):
    """
    Groups cleaned line items by InvoiceID and works out subtotal, tax,
    and total per invoice, plus the customer/date info needed for the
    header.
    """
    invoices = []
    for invoice_id, group in df.groupby("InvoiceID"):
        first = group.iloc[0]
        line_items = []
        subtotal = 0.0
        for _, row in group.iterrows():
            line_total = round(row["Quantity"] * row["UnitPrice"], 2)
            subtotal += line_total
            line_items.append({
                "description": row["ItemDescription"],
                "quantity": row["Quantity"],
                "unit_price": row["UnitPrice"],
                "line_total": line_total,
            })

        # per-row TaxRate override if the data has one, otherwise config default
        tax_rate = group["TaxRate"].iloc[0] if "TaxRate" in group.columns and pd.notna(group["TaxRate"].iloc[0]) else config.DEFAULT_TAX_RATE
        tax_amount = round(subtotal * tax_rate, 2)
        total = round(subtotal + tax_amount, 2)

        order_date = first["OrderDate"]
        due_date = order_date + timedelta(days=DUE_DAYS)

        invoices.append({
            "invoice_id": invoice_id,
            "order_date": order_date,
            "due_date": due_date,
            "customer_name": first["CustomerName"],
            "customer_email": first.get("CustomerEmail", ""),
            "customer_address": first.get("CustomerAddress", ""),
            "line_items": line_items,
            "subtotal": round(subtotal, 2),
            "tax_rate": tax_rate,
            "tax_amount": tax_amount,
            "total": total,
        })

    return sorted(invoices, key=lambda x: x["invoice_id"])


# ---------------------------------------------------------------------------
# PDF rendering
# ---------------------------------------------------------------------------
def render_invoice_pdf(invoice, out_dir):
    path = os.path.join(out_dir, f"{invoice['invoice_id']}.pdf")
    doc = SimpleDocTemplate(
        path, pagesize=letter,
        topMargin=0.6 * inch, bottomMargin=0.6 * inch,
        leftMargin=0.6 * inch, rightMargin=0.6 * inch,
    )
    styles = getSampleStyleSheet()
    accent = colors.Color(*config.ACCENT_COLOR)

    title_style = ParagraphStyle(
        "InvoiceTitle", parent=styles["Title"], alignment=TA_RIGHT,
        textColor=accent, fontSize=26, spaceAfter=0,
    )
    small_right = ParagraphStyle(
        "SmallRight", parent=styles["Normal"], alignment=TA_RIGHT, fontSize=9,
        textColor=colors.HexColor("#555555"),
    )
    company_style = ParagraphStyle(
        "Company", parent=styles["Normal"], fontSize=10, leading=14,
    )
    section_heading = ParagraphStyle(
        "SectionHeading", parent=styles["Normal"], fontSize=9,
        textColor=colors.HexColor("#888888"), spaceAfter=4,
    )
    body = ParagraphStyle("Body", parent=styles["Normal"], fontSize=10, leading=14)
    footer_style = ParagraphStyle(
        "Footer", parent=styles["Normal"], fontSize=8.5,
        textColor=colors.HexColor("#777777"), leading=12,
    )

    story = []

    # --- Header: logo + company info on the left, "INVOICE" + meta on the right ---
    logo_cell = ""
    if os.path.exists(config.LOGO_PATH):
        logo_cell = Image(config.LOGO_PATH, width=0.9 * inch, height=0.9 * inch)

    company_info = Paragraph(
        f"<b>{config.COMPANY_NAME}</b><br/>{config.COMPANY_ADDRESS}<br/>"
        f"{config.COMPANY_EMAIL}<br/>{config.COMPANY_PHONE}",
        company_style,
    )

    header_left = Table([[logo_cell, company_info]], colWidths=[0.9 * inch, 2.6 * inch])
    header_left.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
    ]))

    header_right = [
        Paragraph("INVOICE", title_style),
        Spacer(1, 6),
        Paragraph(f"<b>Invoice #:</b> {invoice['invoice_id']}", small_right),
        Paragraph(f"<b>Date:</b> {invoice['order_date'].strftime('%B %d, %Y')}", small_right),
        Paragraph(f"<b>Due:</b> {invoice['due_date'].strftime('%B %d, %Y')}", small_right),
    ]

    header_table = Table([[header_left, header_right]], colWidths=[3.5 * inch, 3.3 * inch])
    header_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 22))

    # --- Bill To ---
    story.append(Paragraph("BILL TO", section_heading))
    bill_to = f"<b>{invoice['customer_name']}</b>"
    if invoice.get("customer_address"):
        bill_to += f"<br/>{invoice['customer_address']}"
    if invoice.get("customer_email"):
        bill_to += f"<br/>{invoice['customer_email']}"
    story.append(Paragraph(bill_to, body))
    story.append(Spacer(1, 20))

    # --- Line items table ---
    table_data = [["Description", "Qty", "Unit Price", "Line Total"]]
    for item in invoice["line_items"]:
        table_data.append([
            item["description"],
            f"{item['quantity']:g}",
            f"{config.CURRENCY_SYMBOL}{item['unit_price']:,.2f}",
            f"{config.CURRENCY_SYMBOL}{item['line_total']:,.2f}",
        ])

    items_table = Table(table_data, colWidths=[3.4 * inch, 0.7 * inch, 1.3 * inch, 1.4 * inch])
    items_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), accent),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("ALIGN", (0, 0), (0, -1), "LEFT"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5F7FA")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#DDDDDD")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
    ]))
    story.append(items_table)
    story.append(Spacer(1, 14))

    # --- Totals block ---
    totals_data = [
        ["Subtotal", f"{config.CURRENCY_SYMBOL}{invoice['subtotal']:,.2f}"],
        [f"Tax ({invoice['tax_rate'] * 100:.2f}%)", f"{config.CURRENCY_SYMBOL}{invoice['tax_amount']:,.2f}"],
        ["Total Due", f"{config.CURRENCY_SYMBOL}{invoice['total']:,.2f}"],
    ]
    totals_table = Table(totals_data, colWidths=[5.4 * inch, 1.4 * inch])
    totals_table.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "RIGHT"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
        ("FONTSIZE", (0, -1), (-1, -1), 12),
        ("LINEABOVE", (0, -1), (-1, -1), 0.75, accent),
        ("TOPPADDING", (0, -1), (-1, -1), 8),
        ("TEXTCOLOR", (0, -1), (-1, -1), accent),
    ]))
    story.append(totals_table)
    story.append(Spacer(1, 34))

    # --- Footer: payment terms/instructions ---
    story.append(Paragraph(config.PAYMENT_TERMS, footer_style))
    story.append(Paragraph(config.PAYMENT_INSTRUCTIONS, footer_style))
    story.append(Spacer(1, 6))
    story.append(Paragraph(
        f"{config.COMPANY_NAME} &nbsp;|&nbsp; {config.COMPANY_WEBSITE} &nbsp;|&nbsp; {config.COMPANY_EMAIL}",
        footer_style,
    ))

    doc.build(story)
    return path


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    os.makedirs(INVOICE_OUTPUT_DIR, exist_ok=True)

    df = load_orders(ORDERS_FILE)

    print("\nCleaning order data...")
    df = clean_orders(df)
    print(f"  -> {len(df)} clean line items remaining")

    print("\nCalculating invoice totals...")
    invoices = build_invoice_records(df)

    print(f"\nGenerating {len(invoices)} PDF invoice(s)...")
    generated_paths = []
    for invoice in invoices:
        path = render_invoice_pdf(invoice, INVOICE_OUTPUT_DIR)
        generated_paths.append(path)
        print(f"  -> {invoice['invoice_id']}: {config.CURRENCY_SYMBOL}{invoice['total']:,.2f} -> {path}")

    total_invoiced = round(sum(inv["total"] for inv in invoices), 2)
    total_tax = round(sum(inv["tax_amount"] for inv in invoices), 2)

    # simple batch summary CSV, useful for reconciling against accounting software
    summary_df = pd.DataFrame([{
        "InvoiceID": inv["invoice_id"],
        "CustomerName": inv["customer_name"],
        "OrderDate": inv["order_date"].strftime("%Y-%m-%d"),
        "DueDate": inv["due_date"].strftime("%Y-%m-%d"),
        "Subtotal": inv["subtotal"],
        "TaxAmount": inv["tax_amount"],
        "Total": inv["total"],
    } for inv in invoices])
    summary_path = os.path.join("output", "invoice_summary.csv")
    summary_df.to_csv(summary_path, index=False)

    print("\n" + "=" * 50)
    print("BATCH INVOICE SUMMARY")
    print("=" * 50)
    print(f"Invoices generated : {len(invoices)}")
    print(f"Total invoiced     : {config.CURRENCY_SYMBOL}{total_invoiced:,.2f}")
    print(f"Total tax collected: {config.CURRENCY_SYMBOL}{total_tax:,.2f}")
    print(f"PDFs saved to      : {INVOICE_OUTPUT_DIR}/")
    print(f"Summary CSV        : {summary_path}")


if __name__ == "__main__":
    main()
