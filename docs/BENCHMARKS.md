# Benchmark results

Run `python benchmark.py` from the repository root. The script generates deterministic synthetic input and validates page, link or SKU counts for every workload. Each time is wall-clock analysis time, measured three times using Python's monotonic performance counter.

Environment: Windows build 26300, Python 3.11.9, local workspace. Filesystem cache was not cleared between runs. Input generation and JSON serialization are outside the measured interval. Result size is the unindented JSON byte count. Measurements are observations on this machine and dataset.

| SKUs | Links | Input bytes | Report bytes | Runs (seconds) | Median (seconds) |
| ---: | ---: | ---: | ---: | --- | ---: |
| 1000 | — | 63440 | 582790 | 0.4988, 0.4376, 0.4245 | 0.4376 |
| 5000 | — | 316664 | 2914063 | 2.3604, 2.2909, 2.4243 | 2.3604 |
| 10000 | — | 633332 | 5828585 | 6.2014, 7.3097, 5.1034 | 6.2014 |

Each SKU includes synthetic volume, cost and fee values. The scenario changes shipping, return and ad rates and includes proportional fee refunds. The workload exercises CSV validation, exact arithmetic, ranking and aggregation.
