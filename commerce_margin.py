"""Calculate expected e-commerce contribution margins and price thresholds."""

import argparse
import csv
import sys
import unicodedata
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from pathlib import Path
from tempfile import NamedTemporaryFile

FIELDS = (
    "sku", "price", "unit_cost", "outbound_shipping", "packaging", "fixed_fee",
    "fee_pct", "ad_pct", "return_pct", "return_shipping", "recover_cost_pct",
    "target_margin_pct",
)
OUTPUT = (
    "expected_revenue", "expected_cost", "expected_profit", "expected_margin_pct",
    "break_even_price", "target_price", "stress_profit", "status",
)


def number(value, label, maximum):
    text = str(value).strip()
    if len(text) > 128:
        raise ValueError(f"{label} is too long")
    try:
        decimal = Decimal(text)
    except InvalidOperation as exc:
        raise ValueError(f"{label} must be numeric") from exc
    if not decimal.is_finite() or not 0 <= decimal <= maximum:
        raise ValueError(f"{label} must be between 0 and {maximum}")
    if decimal.is_zero():
        return Fraction(0)
    _, digits, exponent = decimal.as_tuple()
    # Trim trailing zeroes before checking precision without context rounding.
    while digits[-1] == 0:
        digits = digits[:-1]
        exponent += 1
    if exponent < -8:
        raise ValueError(f"{label} allows at most eight decimal places")
    return Fraction(decimal)


def format_cents(cents):
    whole, remainder = divmod(abs(cents), 100)
    return f"{'-' if cents < 0 else ''}{whole}.{remainder:02d}"


def money(value):
    scaled = abs(value) * 100
    cents, remainder = divmod(scaled.numerator, scaled.denominator)
    cents += 2 * remainder >= scaled.denominator
    return format_cents(-cents if value < 0 else cents)


def threshold(fixed_cost, factor):
    if factor < 0 or (factor == 0 and fixed_cost > 0):
        return ""
    if fixed_cost == 0:
        return "0.01"
    scaled = fixed_cost * 100 / factor
    cents = -(-scaled.numerator // scaled.denominator)
    return format_cents(cents)


def sku_text(value):
    if value is None or not str(value).strip():
        raise ValueError("missing SKU")
    sku = str(value).strip()
    if any(unicodedata.category(char) in {"Cc", "Cf"} for char in sku):
        raise ValueError("SKU contains control or formatting characters")
    return sku


def calc(row, stress_pp=Decimal("5")):
    sku_text(row["sku"])
    values = {}
    for field in FIELDS[1:]:
        percent = field.endswith("_pct")
        values[field] = number(row[field], field, 100 if percent else 10**12)
        if percent:
            values[field] /= 100
    price = values["price"]
    if price <= 0:
        raise ValueError("price must be positive")
    stress_delta = number(stress_pp, "stress percentage points", 100) / 100
    returns = values["return_pct"]
    fee_and_ads = values["fee_pct"] + values["ad_pct"]
    fulfillment = values["outbound_shipping"] + values["packaging"] + values["fixed_fee"]

    def model(return_rate):
        product_cost = values["unit_cost"] * (1 - return_rate * values["recover_cost_pct"])
        fixed_cost = product_cost + fulfillment + return_rate * values["return_shipping"]
        return fixed_cost, 1 - return_rate - fee_and_ads

    fixed_cost, factor = model(returns)
    revenue = price * (1 - returns)
    total_cost = fixed_cost + price * fee_and_ads
    profit = revenue - total_cost
    stress_cost, stress_factor = model(min(1, returns + stress_delta))
    target_factor = factor - values["target_margin_pct"] * (1 - returns)
    if profit < 0:
        status = "LOSS"
    elif profit > 0:
        status = "PROFIT"
    else:
        status = "BREAK_EVEN"
    return {
        "expected_revenue": money(revenue),
        "expected_cost": money(total_cost),
        "expected_profit": money(profit),
        "expected_margin_pct": money(profit / revenue * 100) if revenue else "",
        "break_even_price": threshold(fixed_cost, factor),
        "target_price": threshold(fixed_cost, target_factor) if revenue else "",
        "stress_profit": money(price * stress_factor - stress_cost),
        "status": status,
    }


def convert(input_path, output_path, stress_pp):
    if input_path.resolve() == output_path.resolve() or (
        output_path.exists() and input_path.samefile(output_path)
    ):
        raise ValueError("input and output must differ")
    if output_path.is_symlink():
        raise ValueError("output cannot be a symbolic link")
    number(stress_pp, "stress percentage points", 100)
    seen = set()
    temporary_path = None
    try:
        with input_path.open(newline="", encoding="utf-8-sig") as source:
            reader = csv.DictReader(source, strict=True)
            headers = reader.fieldnames or []
            if not set(FIELDS).issubset(headers) or len(headers) != len(set(headers)):
                raise ValueError("CSV requires unique headers including: " + ", ".join(FIELDS))
            with NamedTemporaryFile(
                mode="w", newline="", encoding="utf-8-sig", dir=output_path.parent, delete=False
            ) as output:
                temporary_path = Path(output.name)
                writer = csv.DictWriter(output, fieldnames=("sku",) + OUTPUT)
                writer.writeheader()
                try:
                    for row in reader:
                        if None in row or any(value is None for value in row.values()):
                            raise ValueError("incorrect number of columns")
                        sku = sku_text(row["sku"])
                        key = sku.casefold()
                        if key in seen:
                            raise ValueError("duplicate SKU")
                        result = calc(row, stress_pp)
                        seen.add(key)
                        # Spreadsheet applications can interpret these prefixes as formulas.
                        if unicodedata.normalize("NFKC", sku).startswith(("=", "+", "-", "@")):
                            sku = "'" + sku
                        writer.writerow({"sku": sku, **result})
                except (csv.Error, ValueError) as exc:
                    raise ValueError(f"CSV line {reader.line_num}: {exc}") from exc
                if not seen:
                    raise ValueError("input contains no products")
        temporary_path.replace(output_path)
    finally:
        if temporary_path:
            temporary_path.unlink(missing_ok=True)
    return len(seen)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--stress-pp", default="5", help="Add 0 to 100 percentage points to returns (default: 5)")
    args = parser.parse_args(argv)
    try:
        count = convert(args.input, args.output, args.stress_pp)
    except (OSError, ValueError, csv.Error) as exc:
        parser.error(str(exc))
    print(f"Processed {count} SKUs -> {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
