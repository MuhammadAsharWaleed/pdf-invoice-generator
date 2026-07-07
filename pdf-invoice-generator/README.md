# PDF Invoice Generator

Takes a CSV of customer orders and turns it into a batch of branded PDF
invoices - the thing a small business, freelancer, or online store needs
every month and usually ends up doing by hand in Word or an invoicing app.

Built this as a template for the "I have a spreadsheet of orders, can you
just generate the invoices for me" freelance job. Meant to be rebranded per
client, not used as-is - read "Adapting this for a real client" before
pointing it at real data.

## What it does

1. **Reads order data.** One CSV, one row per line item, grouped by
   `InvoiceID` - matches how a real order export usually looks (a customer
   can buy several things in one order).
2. **Cleans it up.** Trims stray whitespace, fixes number formatting, and
   catches line items missing something essential (price, quantity,
   description) - those get skipped and reported instead of silently
   producing a broken invoice.
3. **Does the invoice math.** Groups line items by invoice, calculates
   subtotal, applies tax, works out the total - tax rate configurable
   globally or per-invoice if the data has a `TaxRate` column.
4. **Generates a real PDF per invoice** with ReportLab: logo, company
   details, itemized table, tax breakdown, total due, payment terms.
5. **Batch-runs the whole thing.** Point it at a CSV with hundreds of line
   items across dozens of invoices - one PDF per invoice, plus a summary
   CSV for reconciling against accounting software.

## Project structure

```
pdf-invoice-generator/
├── config.py                    # Company details, tax rate, logo path, payment terms
├── generate_sample_logo.py      # Makes a placeholder logo (swap for a real one)
├── generate_sample_orders.py    # Makes a fake, realistically messy orders CSV
├── invoice_generator.py         # The actual pipeline: clean -> calculate -> render PDFs
├── requirements.txt
├── assets/
│   └── logo.png                 # Placeholder logo (replace this)
├── data/
│   └── orders.csv               # Sample input (generated, not real data)
└── output/
    ├── invoice_summary.csv      # One row per invoice: totals, dates, customer
    └── invoices/
        ├── INV-1001.pdf
        ├── INV-1002.pdf
        └── ...
```

## Getting started

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. (Optional) Generate a placeholder logo and sample order data -
#    skip both if you're using a real logo and real client data
python generate_sample_logo.py
python generate_sample_orders.py

# 3. Generate the invoices
python invoice_generator.py
```

Generated PDFs land in `output/invoices/`, one file per `InvoiceID`.

## Adapting this for a real client

- **Company branding.** Everything in `config.py` - company name, address,
  email, phone, website, tax rate, payment terms, accent color. This is
  the only file you should need to edit for a normal rebrand.
- **Logo.** Replace `assets/logo.png` with the client's real logo (PNG,
  transparent background looks best). Update `LOGO_PATH` in `config.py`
  if you rename or relocate the file.
- **Column names.** `invoice_generator.py` expects `InvoiceID`, `OrderDate`,
  `CustomerName`, `CustomerEmail`, `CustomerAddress`, `ItemDescription`,
  `Quantity`, `UnitPrice`. Rename the client's export to match, or adjust
  the column references in `clean_orders()` and `build_invoice_records()`.
- **Tax rate.** `DEFAULT_TAX_RATE` in `config.py` applies to every invoice
  by default. If the client operates across regions with different rates,
  add a `TaxRate` column to the orders CSV (per line item or per invoice) -
  the script checks for it and uses it automatically when present.
- **Payment due window.** `DUE_DAYS` at the top of `invoice_generator.py`
  controls how far out the due date is from the order date (defaults to
  15 days).
- **Multi-currency.** `CURRENCY_SYMBOL` in `config.py` is a plain string
  prefix - fine for single-currency clients. For multi-currency billing
  you'd want a per-invoice field instead.

## Notes on the sample data

`generate_sample_orders.py` creates 25 fake invoices across a handful of
fictional customers and services, with a couple of deliberately broken
rows (missing quantity/price) so you can see the cleaning step catch them
in the console output. None of it is real customer data - delete
`data/orders.csv` once you're working with an actual export.

`generate_sample_logo.py` creates a placeholder badge logo purely so the
PDFs have something in the logo slot. Replace it before sending invoices
to anyone.

## Tech stack

- **pandas** - reading, cleaning, grouping order data
- **ReportLab** - building the PDF invoices (tables, styling, layout)
- **Pillow** - used only by the sample logo generator

## License

MIT - use, modify, resell as part of your own client work.
