# Architecture and model

`commerce_margin.py` supplies exact numeric validation, half-up display rounding and upward cent thresholds. `decision_engine.py` streams validated rows into scenario records, aggregates unrounded contribution, and sorts by exact monthly delta. `dashboard.py` connects that same model to a local server. The browser lazily renders 30 result rows at a time and exports the full dataset. The public demo is generated from the same Python engine and serves fixed synthetic scenarios.

## Unit economics

For price **P**, return probability **r**, proportional fee fraction **f**, ad fraction **a**, and refunded share of proportional fees **q**:

- Retained revenue = `P × (1 − r)`.
- Fees = `P × f × (1 − r × q)`.
- Advertising = `P × a`.
- Operating cost = `unit_cost × (1 − r × recovery) + outbound_shipping + packaging + fixed_fee + r × return_shipping`.
- Contribution = retained revenue minus fees, advertising and operating cost.
- Monthly contribution = exact contribution multiplied by modeled units. Totals round after summing.

The price threshold divides operating cost by the applicable contribution factor, then rounds up. The target formula also subtracts the target share of retained revenue from the factor. A positive zero-cost solution has a 0.01 minimum price. Zero retained revenue makes margin and target price undefined. Absolute volume stays fixed when price changes. Input precision is up to eight decimal places and outputs use a two-decimal currency convention. Taxes, FX, tiered fees, partial refunds, financing, overhead and sales elasticity are outside the model.

## Alternatives

| Tool | Useful when |
| --- | --- |
| [Shopify Profit Margin Calculator](https://www.shopify.com/tools/profit-margin-calculator) | Checking a per-item margin with straightforward cost and markup inputs |
| [Amazon fee and cost estimates](https://sell.amazon.com/pricing/estimate) | Estimating Amazon-specific fees and comparing fulfillment methods |
| CommerceMargin | Applying seller-defined assumptions to a whole CSV catalog and comparing exact baseline and stress scenarios offline |

CommerceMargin complements marketplace estimators by taking their results as explicit input assumptions. It does not connect to storefronts or synchronize fees.
