"""Deterministic synthetic input benchmark. Run from the repository root."""

import json
import platform
from statistics import median
from time import perf_counter


def timed(function):
    elapsed = []
    for _ in range(3):
        start = perf_counter()
        report = function()
        elapsed.append(perf_counter() - start)
    return report, dict(samples=[round(value, 4) for value in elapsed], median=round(median(elapsed), 4))


from decision_engine import compare
from commerce_margin import FIELDS

def dataset(count):
    header = ",".join((*FIELDS, "monthly_units")) + "\n"
    return header + "".join(
        f"ITEM-{index:05},{45 + index % 150}.99,15.75,8.60,0.55,0.20,13.9,7,9,10.20,65,20,{1 + index % 350}\n"
        for index in range(count)
    )

def measure():
    results = []
    for count in (1000, 5000, 10000):
        csv_source = dataset(count)
        scenario = {"shipping_multiplier": "1.20", "return_pct_delta": "5", "ad_pct_delta": "3", "fee_refund_pct": "25"}
        report, times = timed(lambda: compare(csv_source, scenario))
        assert report["sku_count"] == count and len(report["products"]) == count
        results.append(dict(skus=count, input_bytes=len(csv_source.encode()),
                            report_bytes=len(json.dumps(report).encode()), seconds=times))
    return results


if __name__ == "__main__":
    print(json.dumps({"system": platform.platform(), "python": platform.python_version(),
                      "workloads": measure()}, indent=2))
