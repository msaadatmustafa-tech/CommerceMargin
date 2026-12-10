# CommerceMargin

[![Tests](https://github.com/msaadatmustafa-tech/CommerceMargin/actions/workflows/tests.yml/badge.svg)](https://github.com/msaadatmustafa-tech/CommerceMargin/actions/workflows/tests.yml)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB)](#quick-start)
[![MIT license](https://img.shields.io/badge/License-MIT-305a46)](LICENSE)
[![Latest release](https://img.shields.io/github/v/release/msaadatmustafa-tech/CommerceMargin)](https://github.com/msaadatmustafa-tech/CommerceMargin/releases/latest)

**CommerceMargin is an offline e-commerce contribution margin calculator for batch CSV pricing.** Compare the impact of price, shipping, advertising, returns and proportional fee refunds across up to 10,000 SKUs. See which products lose money, what they need to charge to break even, and their modeled monthly contribution.

[**Try the interactive sample demo**](https://msaadatmustafa-tech.github.io/CommerceMargin/) · [Desktop screenshot](docs/screenshots/workspace.png) · [Mobile screenshot](docs/screenshots/workspace-mobile.png)

![CommerceMargin dashboard showing scenario totals, loss counts and SKU-level price thresholds](docs/screenshots/workspace.png)

## Quick start

Use Python 3.10 or newer. The CLI and local dashboard use the Python standard library.

```sh
git clone https://github.com/msaadatmustafa-tech/CommerceMargin.git
cd CommerceMargin
python dashboard.py
```

Open `http://127.0.0.1:8766` and select **Run sample**. On Windows, you can also launch `Start-Windows.bat`.


To use your own data, copy the [catalog template](examples/demo.csv), select it in the local workspace and set your scenario assumptions. Filter results by loss or target status. CSV and JSON exports include the complete report.

```sh
python decision_engine.py examples/demo.csv --scenario examples/stress.json --output scenario.json
python commerce_margin.py examples/catalog.csv results.csv
```

## Catalog format

| Field | Meaning |
| --- | --- |
| `sku` | Unique SKU, case-insensitive |
| `price`, `unit_cost` | Gross price and product cost per order |
| `outbound_shipping`, `packaging`, `fixed_fee` | Costs incurred on each order |
| `fee_pct`, `ad_pct` | Proportional fee and ad spend on gross price |
| `return_pct`, `return_shipping`, `recover_cost_pct` | Full-refund rate, incremental return shipping, and product cost recovered on return |
| `target_margin_pct` | Target contribution as a share of expected retained revenue |
| `monthly_units` | Optional scenario volume. Defaults to one per SKU |

Use UTF-8 CSV, one currency per catalog, decimal points and percentages from 0 to 100. Scenario deltas are percentage points. The comparison ranks SKUs by the exact monthly contribution change, then rounds the displayed values. Rates and volume are seller-supplied assumptions. See the [calculation and limits](docs/ARCHITECTURE.md).

## Frequently asked questions

**Does it use live Amazon, Etsy or Shopify fees?** Supply the fees applicable to your account and product. CommerceMargin applies those assumptions consistently across the catalog.

**What does a blank target price mean?** The required margin is undefined or unattainable under the supplied rates. Review the modeled costs and retained revenue before using the threshold.

**Where does the data go?** The dashboard processes CSV data on your computer. The public demo uses published synthetic reports and has no upload control.

## Development

```sh
python -m unittest discover -s tests -v
python -m pip install -r requirements-dev.txt
python -m playwright install chromium
python tests/browser_smoke.py
python benchmark.py
```

See [architecture and alternatives](docs/ARCHITECTURE.md), [benchmark methodology and results](docs/BENCHMARKS.md), [contribution guidelines](CONTRIBUTING.md), and the [security policy](SECURITY.md).

Maintained by [Saadat Mustafa (Zari Khan)](https://github.com/msaadatmustafa-tech).
