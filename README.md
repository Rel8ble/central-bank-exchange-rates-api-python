# Exchange rates API in Python: official ECB, NBP, CNB, Bank of Canada and Norges Bank FX rates (latest and historical) to JSON/CSV

A short tutorial for pulling **official central bank exchange rates** into Python, latest or historical, with the [Central Bank Exchange Rates](https://apify.com/rel8ble/central-bank-exchange-rates) actor on Apify. It reads the European Central Bank, National Bank of Poland, Czech National Bank, Bank of Canada and Norges Bank reference rates (150+ currencies, history back to 1999 for the ECB), lets you pick any base currency, and labels every row with the bank and how the number was calculated. Useful when accounting, invoicing or VAT rules ask for "the ECB rate" (or NBP/CNB) on a specific date.

> Disclosure: I built this actor; it's a paid tool on Apify ($0.50 per 1,000 results). The code in this repo is MIT-licensed.

## How it works

Each bank has a small adapter that calls its own open-data service (ECB SDMX CSV, NBP JSON tables A/B, CNB fixing files, Bank of Canada Valet, Norges Bank SDMX) and parses the result into "home currency per 1 unit" figures. Rates are then re-expressed for your base currency using the same bank's same-day fixing; those rows are marked `cross rate via EUR` (or PLN, CZK, ...) so you always know which numbers are published and which are calculated. Plain HTTP, no API key, no browser. A latest-rates run takes about 2 seconds.

## Quick start (Python)

```bash
pip install "apify-client>=3"
```

```python
from apify_client import ApifyClient

client = ApifyClient("<YOUR_APIFY_TOKEN>")

run = client.actor("rel8ble/central-bank-exchange-rates").call(run_input={
    "sources": ["ecb"],
    "baseCurrency": "USD",
    "currencies": ["EUR", "GBP", "JPY"],
    "startDate": "2026-09-01",
    "endDate": "2026-09-24",
})

for r in client.dataset(run.default_dataset_id).iterate_items():
    print(r["date"], r["pair"], r["rate"], r["calculation"])
```

Leave `startDate` empty to get only the latest published rates.

[`example.py`](example.py) is the runnable version: it converts a list of foreign-currency invoices to EUR at the ECB rate for each invoice date (falling back to the previous business day for weekends and holidays), writes `invoices_eur.csv`, then prints USD/JPY from all five banks side by side.

## Quick start (Node.js)

```js
import { ApifyClient } from 'apify-client';

const client = new ApifyClient({ token: '<YOUR_APIFY_TOKEN>' });
const run = await client.actor('rel8ble/central-bank-exchange-rates').call({
    sources: ['nbp'], currencies: ['USD', 'EUR'], startDate: '2026-06-30', endDate: '2026-06-30',
});
const { items } = await client.dataset(run.defaultDatasetId).listItems();
console.log(items.map((r) => `${r.pair} ${r.rate} (${r.nbpTable})`));
```

## Input

| Field | Default | What it does |
|---|---|---|
| `sources` | `["ecb"]` | Any of `ecb`, `nbp`, `cnb`, `boc`, `norgesbank`; several = side-by-side comparison |
| `baseCurrency` | each bank's own | e.g. `USD`: every row reads "1 USD = x quote" |
| `currencies` | all | Quote currencies to keep, e.g. `["EUR","GBP","JPY"]` |
| `startDate` / `endDate` | latest | `YYYY-MM-DD`; empty start date = latest published rates only |
| `maxResults` | 0 (no limit) | Cap on total rows |

## Output sample (real rows, 24 Sep 2026, base USD)

```json
[
  {
    "date": "2026-09-24", "base": "USD", "quote": "EUR", "pair": "USD/EUR",
    "rate": 0.8797396, "inverseRate": 1.1367, "quoteName": "Euro",
    "source": "ecb", "sourceHomeCurrency": "EUR", "calculation": "official",
    "sourcePublishedRate": 1.1367, "sourceQuoteConvention": "1 EUR = x USD"
  },
  {
    "date": "2026-09-24", "base": "USD", "quote": "PLN", "pair": "USD/PLN",
    "rate": 3.857, "inverseRate": 0.25926886, "quoteName": "Polish zloty",
    "source": "nbp", "calculation": "official",
    "sourcePublishedRate": 3.857, "sourceQuoteConvention": "1 USD = x PLN",
    "nbpTable": "A 186/A/NBP/2026"
  },
  {
    "date": "2026-09-24", "base": "USD", "quote": "JPY", "pair": "USD/JPY",
    "rate": 158.83146, "inverseRate": 0.0062959819, "quoteName": "Japanese yen",
    "source": "boc", "sourceHomeCurrency": "CAD", "calculation": "cross rate via CAD",
    "sourcePublishedRate": null
  }
]
```

On that day the five banks' USD/JPY came out at 158.48 (NBP), 158.83 (Bank of Canada), 158.85 (CNB), 158.85 (ECB) and 158.86 (Norges Bank). Each bank fixes at a different time of day, so small differences are normal.

## Coverage

| Bank | Currencies | History from |
|---|---|---|
| ECB | 29 vs EUR | 1999 |
| NBP | ~148 vs PLN (table A daily, table B weekly) | 2002 |
| CNB | 30 vs CZK | 1991 |
| Bank of Canada | 24 vs CAD | 2017 |
| Norges Bank | 36 vs NOK | 1980 |

## Price and limits

- **$0.50 per 1,000 results** (one result = one pair, one day, one bank). A daily ECB job for 30 currencies is about $0.33/month; latest rates from all five banks (~270 rows) about $0.14. Apify's free plan includes $5 of monthly credit.
- Business days only: weekends and bank holidays have no rows (most accounting rules use the previous business day, as `example.py` does).
- Cross rates are exact arithmetic on the same day's official fixing, but they are calculated, not published. For a strictly official figure, use the bank's own currency as base.
- NBP table B (exotic currencies) is weekly, on Wednesdays.
- Daily reference rates, not live market quotes. Don't use them for trading.

## Links

- Actor on the Apify Store: https://apify.com/rel8ble/central-bank-exchange-rates
- Apify Python client: https://docs.apify.com/api/client/python

## License

MIT
