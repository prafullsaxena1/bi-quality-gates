"""Quality gates for a tabular report (CSV). Standard library only.

Each gate returns a dict: name, status (PASS / FAIL), detail, count (problem rows) and sample (up to 3 examples).
A report is publishable only when every gate passes.
"""
import csv
import datetime as dt


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def _res(name, ok, detail, count=0, sample=None):
    return {"name": name, "status": "PASS" if ok else "FAIL", "detail": detail, "count": count,
            "sample": (sample or [])[:3]}


def _num(v):
    try:
        return float(str(v).replace(",", ""))
    except (TypeError, ValueError):
        return None


def gate_row_count(rows, expected_min):
    n = len(rows)
    return _res("row_count", n >= expected_min, "%d rows (minimum %d)" % (n, expected_min), 0 if n >= expected_min else expected_min - n)


def gate_required(rows, columns):
    bad = [(i + 2, c) for i, r in enumerate(rows) for c in columns if (r.get(c) is None or str(r.get(c)).strip() == "")]
    return _res("required_fields", not bad, "%d blank required cells in %s" % (len(bad), ",".join(columns)), len(bad),
                ["row %d column %s" % b for b in bad])


def gate_duplicates(rows, key):
    seen, dup = {}, []
    for i, r in enumerate(rows):
        k = tuple(r.get(c, "") for c in key)
        if k in seen:
            dup.append("rows %d and %d key %s" % (seen[k], i + 2, "/".join(k)))
        else:
            seen[k] = i + 2
    return _res("duplicate_keys", not dup, "%d duplicate keys on %s" % (len(dup), ",".join(key)), len(dup), dup)


def gate_numeric(rows, columns):
    bad = [(i + 2, c, r.get(c)) for i, r in enumerate(rows) for c in columns if _num(r.get(c)) is None]
    return _res("numeric_fields", not bad, "%d non-numeric values in %s" % (len(bad), ",".join(columns)), len(bad),
                ["row %d %s=%r" % b for b in bad])


def gate_negative(rows, columns):
    bad = [(i + 2, c, r.get(c)) for i, r in enumerate(rows) for c in columns
           if _num(r.get(c)) is not None and _num(r.get(c)) < 0]
    return _res("no_negative_values", not bad, "%d negative values in %s" % (len(bad), ",".join(columns)), len(bad),
                ["row %d %s=%s" % b for b in bad])


def gate_date_gaps(rows, date_col):
    days = set()
    for r in rows:
        try:
            days.add(dt.date.fromisoformat(str(r.get(date_col, ""))[:10]))
        except ValueError:
            return _res("date_continuity", False, "unparseable date in column %s" % date_col, 1, [str(r.get(date_col))])
    if not days:
        return _res("date_continuity", False, "no dates found", 1)
    lo, hi = min(days), max(days)
    missing = [lo + dt.timedelta(days=d) for d in range((hi - lo).days + 1) if lo + dt.timedelta(days=d) not in days]
    return _res("date_continuity", not missing, "%d missing days between %s and %s" % (len(missing), lo, hi),
                len(missing), [str(m) for m in missing])


def gate_control_total(rows, column, control_total, tolerance=0.005):
    vals = [_num(r.get(column)) for r in rows]
    total = sum(v for v in vals if v is not None)
    gap = abs(total - control_total)
    ok = gap <= abs(control_total) * tolerance
    return _res("control_total", ok, "sum(%s)=%.2f vs control %.2f (gap %.2f, tolerance %.1f%%)" %
                (column, total, control_total, gap, tolerance * 100), 0 if ok else 1)


def run_all(rows, cfg):
    """cfg keys: expected_min, required, key, numeric, date_col, total_col, control_total."""
    out = [gate_row_count(rows, cfg["expected_min"]), gate_required(rows, cfg["required"]),
           gate_duplicates(rows, cfg["key"]), gate_numeric(rows, cfg["numeric"]),
           gate_negative(rows, cfg["numeric"]), gate_date_gaps(rows, cfg["date_col"])]
    if cfg.get("control_total") is not None:
        out.append(gate_control_total(rows, cfg["total_col"], cfg["control_total"]))
    return out


def verdict(results):
    return "PASS" if all(r["status"] == "PASS" for r in results) else "FAIL"
