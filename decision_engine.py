"""Compare exact baseline and scenario contribution margins for a CSV catalog."""

import argparse
import csv
from dataclasses import dataclass
from fractions import Fraction
import io
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from commerce_margin import FIELDS, money, number, sku_text, threshold

MAX_CSV_BYTES = 10_000_000
MAX_ROWS = 10_000
SCENARIO_FIELDS = {
    "price_multiplier": (1, 10),
    "shipping_multiplier": (1, 10),
    "ad_pct_delta": (0, 100),
    "return_pct_delta": (0, 100),
    "fee_refund_pct": (0, 100),
}


@dataclass(frozen=True)
class Scenario:
    price_multiplier: Fraction = Fraction(1)
    shipping_multiplier: Fraction = Fraction(1)
    ad_delta: Fraction = Fraction(0)
    return_delta: Fraction = Fraction(0)
    fee_refund: Fraction = Fraction(0)


def parse_scenario(values):
    if values is None:
        return Scenario()
    if not isinstance(values, dict):
        raise ValueError("Scenario must be a JSON object.")
    unknown = values.keys() - SCENARIO_FIELDS.keys()
    if unknown:
        raise ValueError("Unknown scenario fields: " + ", ".join(sorted(unknown)))
    price, shipping, ads, returns, refund = (
        number(values.get(name, default), name, maximum)
        for name, (default, maximum) in SCENARIO_FIELDS.items()
    )
    if price <= 0:
        raise ValueError("Scenario price multiplier must be positive.")
    return Scenario(price, shipping, ads / 100, returns / 100, refund / 100)


def csv_rows(source):
    if not isinstance(source, str):
        raise ValueError("Choose a UTF-8 catalog CSV.")
    if len(source) > MAX_CSV_BYTES or len(source.encode("utf-8")) > MAX_CSV_BYTES:
        raise ValueError("Catalog exceeds 10 MB.")
    reader = csv.DictReader(io.StringIO(source.removeprefix("\ufeff"), newline=""), strict=True)
    seen = set()
    count = 0
    try:
        fields = reader.fieldnames or []
        if len(fields) != len(set(fields)) or not set(FIELDS).issubset(fields):
            raise ValueError("CSV requires unique headers including: " + ", ".join(FIELDS))
        for row in reader:
            if count >= MAX_ROWS:
                raise ValueError(f"Catalog exceeds {MAX_ROWS:,} SKUs.")
            if None in row or any(value is None for value in row.values()):
                raise ValueError("Incorrect number of columns.")
            sku = sku_text(row["sku"])
            key = sku.casefold()
            if len(sku) > 200 or key in seen:
                raise ValueError("SKU is too long or duplicates an earlier row.")
            values = {}
            for field in FIELDS[1:]:
                is_percent = field.endswith("_pct")
                value = number(row[field], field, 100 if is_percent else 10**12)
                values[field] = value / 100 if is_percent else value
            if values["price"] <= 0:
                raise ValueError("Price must be positive.")
            units_text = row.get("monthly_units", "").strip() or "1"
            values["monthly_units"] = number(units_text, "monthly_units", 10**7)
            values["units_text"] = units_text
            values["sku"] = sku
            seen.add(key)
            count += 1
            yield values
    except (csv.Error, ValueError) as error:
        raise ValueError(f"CSV line {reader.line_num}: {error}") from error
    if not seen:
        raise ValueError("Catalog contains no products.")


def evaluate(row, scenario):
    price = row["price"] * scenario.price_multiplier
    shipping = row["outbound_shipping"] * scenario.shipping_multiplier
    returns = min(1, row["return_pct"] + scenario.return_delta)
    ads = min(1, row["ad_pct"] + scenario.ad_delta)
    fee = row["fee_pct"] * (1 - returns * scenario.fee_refund)
    retained = 1 - returns
    cost = (
        row["unit_cost"] * (1 - returns * row["recover_cost_pct"])
        + shipping + row["packaging"] + row["fixed_fee"] + returns * row["return_shipping"]
    )
    revenue = price * retained
    factor = retained - fee - ads
    profit = price * factor - cost
    margin = profit / revenue if revenue else None
    target = row["target_margin_pct"]
    monthly = profit * row["monthly_units"]
    if profit < 0:
        decision = "LOSS"
    elif margin is None or margin < target:
        decision = "BELOW_TARGET"
    else:
        decision = "MEETS_TARGET"
    return {
        "price": money(price), "revenue": money(revenue), "fees": money(price * fee),
        "ads": money(price * ads), "operating_cost": money(cost), "profit": money(profit),
        "margin_pct": money(margin * 100) if margin is not None else None,
        "break_even": threshold(cost, factor) or None,
        "target_price": (threshold(cost, factor - target * retained) or None) if revenue else None,
        "monthly_profit": money(monthly), "decision": decision,
    }, monthly


def compare(source, scenario=None):
    scenario = parse_scenario(scenario)
    baseline = Scenario()
    products = []
    base_total = stress_total = Fraction(0)
    for row in csv_rows(source):
        base, base_monthly = evaluate(row, baseline)
        changed, scenario_monthly = evaluate(row, scenario)
        base_total += base_monthly
        stress_total += scenario_monthly
        delta = scenario_monthly - base_monthly
        product = dict(sku=row["sku"], units=row["units_text"], base=base, scenario=changed, monthly_delta=money(delta))
        products.append((delta, product))
    products.sort(key=lambda entry: (entry[0], entry[1]["sku"].casefold()))
    items = [product for _, product in products]
    return {
        "schema_version": 1, "sku_count": len(items), "base_monthly_profit": money(base_total),
        "scenario_monthly_profit": money(stress_total), "monthly_delta": money(stress_total - base_total),
        "loss_skus": sum(item["scenario"]["decision"] == "LOSS" for item in items),
        "products": items,
    }


def write_output(output, rendered, inputs):
    if output.suffix.lower() != ".json" or output.is_symlink():
        raise ValueError("Output must be a .json file and cannot be a symbolic link.")
    if any(output.resolve() == source.resolve() or
           (output.exists() and output.samefile(source)) for source in inputs if source):
        raise ValueError("Choose a separate output path.")
    temporary = None
    try:
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=output.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(rendered)
        temporary.replace(output)
    finally:
        if temporary:
            temporary.unlink(missing_ok=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--scenario", type=Path, help="JSON file containing scenario inputs")
    parser.add_argument("--output", type=Path, help="Separate .json report path")
    args = parser.parse_args(argv)
    try:
        if args.catalog.stat().st_size > MAX_CSV_BYTES:
            raise ValueError("Catalog exceeds 10 MB.")
        if args.scenario and args.scenario.stat().st_size > 32_000:
            raise ValueError("Scenario exceeds 32 KB.")
        scenario = json.loads(args.scenario.read_text(encoding="utf-8-sig"), parse_float=str) if args.scenario else None
        report = compare(args.catalog.read_text(encoding="utf-8-sig"), scenario)
        rendered = json.dumps(report, indent=2, ensure_ascii=True) + "\n"
        if args.output:
            write_output(args.output, rendered, (args.catalog, args.scenario))
        else:
            print(rendered, end="")
    except (OSError, ValueError, RecursionError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
