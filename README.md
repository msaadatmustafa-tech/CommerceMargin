# CommerceMargin

[![Tests](https://github.com/msaadatmustafa-tech/CommerceMargin/actions/workflows/tests.yml/badge.svg)](https://github.com/msaadatmustafa-tech/CommerceMargin/actions/workflows/tests.yml) [![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB)](#quick-start) [![MIT license](https://img.shields.io/badge/license-MIT-green)](LICENSE)

**Batch e-commerce profit margin, break-even pricing and return-rate stress testing from a CSV.** Review many SKUs using your own shipping, fee, advertising and refund assumptions. The Python CLI runs offline and generates a spreadsheet-ready report.

## Quick start

Install Python 3.10 or later and run these commands from the repository root. Windows users can substitute `py` for `python`.

```sh
python commerce_margin.py examples/catalog.csv results.csv
python commerce_margin.py examples/catalog.csv stress.csv --stress-pp 10
```

Open the output in Excel, LibreOffice or another spreadsheet and filter `status` for `LOSS`. Compare `expected_profit` with `stress_profit` to see how a rise in returns changes contribution. The [example catalog](examples/catalog.csv) uses synthetic inputs.

| Required column | Meaning |
| --- | --- |
| sku | Unique product identifier, compared without case |
| price | Gross selling price, strictly positive |
| unit_cost | Product cost per order |
| outbound_shipping | Outbound delivery paid by the seller |
| packaging | Packaging and handling |
| fixed_fee | Nonrefundable flat fee |
| fee_pct | Nonrefundable fee as a percentage of gross price |
| ad_pct | Advertising as a percentage of gross price |
| return_pct | Expected full-refund rate |
| return_shipping | Extra seller cost per returned order |
| recover_cost_pct | Share of product cost recovered on returns |
| target_margin_pct | Desired profit as a percentage of expected net revenue |

Use one currency per file. Supply UTF-8 CSV, a dot as a decimal separator, and 0 for unused costs. Percentages range from 0 to 100. Non-percentage amounts can be up to 1 trillion. Inputs support up to eight decimal places. Input errors leave any existing output intact. A leading apostrophe is added to exported SKUs with spreadsheet formula prefixes.

### Example results

| SKU | Expected profit | Break-even price | Target price | Stressed profit |
| --- | ---: | ---: | ---: | ---: |
| JACKET-DEMO | 22.70 | 118.48 | 159.15 | 16.26 |
| BAG-DEMO | 9.32 | 105.21 | 133.10 | 3.62 |
| KEYCHAIN-DEMO | -0.83 | 21.04 | 27.60 | -2.16 |

## Model and output

For gross price **P**, return rate **r**, nonrefundable fee and ad fractions **f** and **a**, and desired margin **m**:

- Expected revenue is **P × (1 − r)**.
- Fixed expected cost is product cost adjusted for recovery, plus outbound shipping, packaging, flat fees, and return shipping weighted by **r**.
- Expected profit is expected revenue minus fixed expected cost and **P × (f + a)**.
- Break-even and target prices divide fixed expected cost by **1 − r − f − a** and **1 − r − f − a − m(1 − r)** respectively, when a positive solution exists.
- Stress profit uses the same model with 5 more percentage points of returns by default, capped at 100%.

Price thresholds round up to the next cent, with a minimum of 0.01. Other monetary values and displayed margin round to two decimals, while loss/profit status uses the exact result. A blank threshold means the model has no attainable positive price or the target margin is undefined. When expected revenue is zero, the margin and target price are blank. The model assumes full refunds, nonrefundable fees and ads, and outbound costs on every order. It excludes tax, exchange rates, overhead, partial refunds and platform-specific refund credits.

## Development

```sh
python -m unittest discover -s tests -v
```

See [Contributing](CONTRIBUTING.md) and [Security](SECURITY.md). Maintained by [Saadat Mustafa (Zari Khan)](https://github.com/msaadatmustafa-tech).
