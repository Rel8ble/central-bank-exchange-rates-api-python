"""Convert invoices to EUR at the official ECB rate for each invoice date,
and compare one pair across five central banks.

Usage:
    pip install -r requirements.txt
    APIFY_TOKEN=<YOUR_APIFY_TOKEN> python example.py
"""
import csv
import os
from datetime import date, timedelta

from apify_client import ApifyClient

TOKEN = os.environ.get("APIFY_TOKEN", "<YOUR_APIFY_TOKEN>")
ACTOR = "rel8ble/central-bank-exchange-rates"

# Invoices in foreign currencies that must be booked in EUR.
INVOICES = [
    {"id": "INV-1001", "date": "2026-09-01", "currency": "USD", "amount": 1250.00},
    {"id": "INV-1002", "date": "2026-09-06", "currency": "GBP", "amount": 480.00},  # a Sunday
    {"id": "INV-1003", "date": "2026-09-15", "currency": "JPY", "amount": 210000},
    {"id": "INV-1004", "date": "2026-09-22", "currency": "CHF", "amount": 900.00},
]

client = ApifyClient(TOKEN)

# 1) ECB history covering every invoice date (plus a few days back for weekends).
first = min(date.fromisoformat(i["date"]) for i in INVOICES) - timedelta(days=7)
last = max(i["date"] for i in INVOICES)
run = client.actor(ACTOR).call(run_input={
    "sources": ["ecb"],
    "currencies": sorted({i["currency"] for i in INVOICES}),
    "startDate": first.isoformat(),
    "endDate": last,
})

# ECB rows read "1 EUR = rate quote", keyed by (date, quote).
rates = {(r["date"], r["quote"]): r["rate"]
         for r in client.dataset(run["defaultDatasetId"]).iterate_items()}


def ecb_rate(day: str, currency: str):
    """Rate on that day, or the previous business day (weekends/holidays)."""
    d = date.fromisoformat(day)
    for _ in range(10):
        if (d.isoformat(), currency) in rates:
            return d.isoformat(), rates[(d.isoformat(), currency)]
        d -= timedelta(days=1)
    raise LookupError(f"no ECB rate for {currency} near {day}")


with open("invoices_eur.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["invoice", "date", "currency", "amount", "rate_date", "eur_per_unit", "amount_eur"])
    for inv in INVOICES:
        rate_date, rate = ecb_rate(inv["date"], inv["currency"])
        eur = round(inv["amount"] / rate, 2)
        w.writerow([inv["id"], inv["date"], inv["currency"], inv["amount"],
                    rate_date, round(1 / rate, 6), eur])
        print(f'{inv["id"]}: {inv["amount"]:>10} {inv["currency"]} = {eur:>9} EUR '
              f'(ECB {rate_date})')
print("wrote invoices_eur.csv")

# 2) Same pair, latest fixing, from all five banks side by side.
run = client.actor(ACTOR).call(run_input={
    "sources": ["ecb", "nbp", "cnb", "boc", "norgesbank"],
    "baseCurrency": "USD",
    "currencies": ["JPY"],
})
print("\nUSD/JPY, latest fixing per bank:")
for r in client.dataset(run["defaultDatasetId"]).iterate_items():
    print(f'  {r["source"]:<11} {r["date"]}  {r["rate"]:.2f}  ({r["calculation"]})')
