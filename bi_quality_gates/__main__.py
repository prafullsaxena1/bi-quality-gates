"""CLI: python -m bi_quality_gates report.csv --key date,region --date-col date --numeric revenue,units
--required date,region,revenue --expected-min 90 [--total-col revenue --control-total 12345.6] [--json out.json]
Exit code 0 = all gates pass, 1 = at least one gate failed."""
import argparse
import json
import sys

from . import gates


def main(argv=None):
    p = argparse.ArgumentParser(prog="bi_quality_gates")
    p.add_argument("csv")
    p.add_argument("--key", required=True, help="comma-separated unique key columns")
    p.add_argument("--date-col", required=True)
    p.add_argument("--numeric", required=True, help="comma-separated numeric columns")
    p.add_argument("--required", default="", help="comma-separated columns that must not be blank")
    p.add_argument("--expected-min", type=int, default=1)
    p.add_argument("--total-col")
    p.add_argument("--control-total", type=float)
    p.add_argument("--json")
    a = p.parse_args(argv)
    split = lambda s: [x for x in s.split(",") if x]
    cfg = dict(expected_min=a.expected_min, required=split(a.required) or split(a.key), key=split(a.key),
               numeric=split(a.numeric), date_col=a.date_col, total_col=a.total_col, control_total=a.control_total)
    results = gates.run_all(gates.read_csv(a.csv), cfg)
    for r in results:
        print("%-4s %-18s %s" % (r["status"], r["name"], r["detail"]))
        for s in r["sample"]:
            print("       e.g.", s)
    v = gates.verdict(results)
    print("VERDICT:", v)
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump({"verdict": v, "gates": results}, f, indent=2)
    return 0 if v == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
