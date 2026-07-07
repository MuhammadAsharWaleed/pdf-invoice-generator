"""
config.py

Everything a freelancer would need to change per client lives here, so
nobody has to go hunting through invoice_generator.py to rebrand this for
a new business.

Edit the values below - nothing else in the project needs to change for
a basic rebrand.
"""

COMPANY_NAME = "Brightwood Studio"
COMPANY_ADDRESS = "118 Harbor View Rd, Austin, TX 73301"
COMPANY_EMAIL = "billing@brightwoodstudio.com"
COMPANY_PHONE = "+1 (512) 555-0148"
COMPANY_WEBSITE = "www.brightwoodstudio.com"
LOGO_PATH = "assets/logo.png"

# Applied to every invoice unless a per-order tax rate is given in the data
DEFAULT_TAX_RATE = 0.0825   # 8.25% - swap for your client's local sales tax

# Cosmetic / informational only
CURRENCY_SYMBOL = "$"
PAYMENT_TERMS = "Payment due within 15 days of invoice date."
PAYMENT_INSTRUCTIONS = "Pay by bank transfer or check. Reference the invoice number in your payment."

# Accent color for headers/tables in the generated PDFs (RGB, 0-1 scale)
ACCENT_COLOR = (0.10, 0.25, 0.36)   # dark navy, matches the sample logo
