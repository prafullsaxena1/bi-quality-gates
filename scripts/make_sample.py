"""Write synthetic daily revenue feeds: one clean, one with injected defects (seeded, reproducible).
Usage: python scripts/make_sample.py <out_dir> [YYYY-MM-DD end date]. No real data."""
import csv
import datetime as dt
import os
import random
import sys

REGIONS = ["North", "South", "East", "West"]


def build(end, days=30, seed=7):
    rnd = random.Random(seed)
    rows = []
    for d in range(days):
        day = end - dt.timedelta(days=days - 1 - d)
        for reg in REGIONS:
            rows.append({"date": day.isoformat(), "region": reg, "revenue": round(rnd.uniform(900, 1500), 2),
                         "units": rnd.randint(40, 120)})
    return rows


def dirty(rows):
    rows = [dict(r) for r in rows]
    rows.append(dict(rows[5]))                       # duplicate key
    rows[10]["revenue"] = "n/a"                      # non-numeric
    rows[20]["units"] = -15                          # negative
    rows[30]["region"] = ""                          # blank required
    rows = [r for r in rows if r["date"] != rows[60]["date"]]  # a whole day missing
    return rows


def write(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["date", "region", "revenue", "units"])
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    out = sys.argv[1]
    end = dt.date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else dt.date.today()
    os.makedirs(out, exist_ok=True)
    clean = build(end)
    write(os.path.join(out, "clean.csv"), clean)
    write(os.path.join(out, "dirty.csv"), dirty(clean))
    total = round(sum(float(r["revenue"]) for r in clean), 2)
    with open(os.path.join(out, "control_total.txt"), "w") as f:
        f.write(str(total))
    print("wrote clean.csv, dirty.csv, control total", total)
