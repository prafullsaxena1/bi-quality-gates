"""Daily demo run: build synthetic feeds, run all gates on a clean and a defective copy, publish status.
Expected outcome: clean = PASS, defective = FAIL (proves the gates catch problems). Exit 1 if that expectation breaks."""
import datetime as dt
import html
import json
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from bi_quality_gates import gates  # noqa: E402
import make_sample  # noqa: E402

START, END = "<!-- STATUS:START -->", "<!-- STATUS:END -->"
CFG = dict(expected_min=120, required=["date", "region", "revenue", "units"], key=["date", "region"],
           numeric=["revenue", "units"], date_col="date", total_col="revenue")


def run(today):
    with tempfile.TemporaryDirectory() as d:
        clean = make_sample.build(today)
        control = round(sum(float(r["revenue"]) for r in clean), 2)
        make_sample.write(os.path.join(d, "clean.csv"), clean)
        make_sample.write(os.path.join(d, "dirty.csv"), make_sample.dirty(clean))
        out = {}
        for name in ("clean", "dirty"):
            res = gates.run_all(gates.read_csv(os.path.join(d, name + ".csv")), dict(CFG, control_total=control))
            out[name] = {"verdict": gates.verdict(res), "gates": res}
    return {"date": today.isoformat(), "control_total": control, "feeds": out,
            "expectation_met": out["clean"]["verdict"] == "PASS" and out["dirty"]["verdict"] == "FAIL"}


def table(feed):
    lines = ["| Gate | Result | Detail |", "|---|---|---|"]
    for g in feed["gates"]:
        lines.append("| %s | %s | %s |" % (g["name"], g["status"], g["detail"].replace("|", "/")))
    return "\n".join(lines)


def readme_block(s):
    return "%s\n**Run date %s (synthetic data).** Clean feed: **%s**. Defective feed: **%s** (the gates are expected to catch it).\n\n" \
           "Clean feed\n\n%s\n\nDefective feed\n\n%s\n%s" % (START, s["date"], s["feeds"]["clean"]["verdict"],
                                                              s["feeds"]["dirty"]["verdict"], table(s["feeds"]["clean"]),
                                                              table(s["feeds"]["dirty"]), END)


def page(s):
    def rows(feed):
        return "".join("<tr><td>%s</td><td class=%s>%s</td><td>%s</td></tr>" % (
            html.escape(g["name"]), g["status"].lower(), g["status"], html.escape(g["detail"])) for g in feed["gates"])
    return ("<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
            "<title>BI Quality Gates: daily status</title><meta name=description content='Daily run of reusable data quality gates "
            "(duplicates, blanks, totals, date gaps) on a synthetic report feed.'>"
            "<style>body{font:16px/1.5 -apple-system,Arial,sans-serif;max-width:900px;margin:24px auto;padding:0 16px;color:#1f2933}"
            "table{border-collapse:collapse;width:100%%}td,th{border:1px solid #d5dbe1;padding:6px 8px;text-align:left}"
            ".pass{color:#006b4e;font-weight:600}.fail{color:#b3261e;font-weight:600}</style>"
            "<h1>BI Quality Gates: daily status</h1><p>Run date %s on synthetic data. Clean feed: <b>%s</b>. Defective feed: <b>%s</b>.</p>"
            "<h2>Clean feed</h2><table><tr><th>Gate</th><th>Result</th><th>Detail</th></tr>%s</table>"
            "<h2>Defective feed (defects injected on purpose)</h2><table><tr><th>Gate</th><th>Result</th><th>Detail</th></tr>%s</table>"
            "<p><a href='https://github.com/prafullsaxena1/bi-quality-gates'>Code on GitHub</a> by Prafull Saxena. No employer or client data.</p></html>"
            % (s["date"], s["feeds"]["clean"]["verdict"], s["feeds"]["dirty"]["verdict"], rows(s["feeds"]["clean"]),
               rows(s["feeds"]["dirty"])))


def main():
    s = run(dt.datetime.now(dt.timezone.utc).date())
    os.makedirs(os.path.join(ROOT, "docs"), exist_ok=True)
    with open(os.path.join(ROOT, "docs", "status.json"), "w", encoding="utf-8") as f:
        json.dump(s, f, indent=2)
    with open(os.path.join(ROOT, "docs", "index.html"), "w", encoding="utf-8") as f:
        f.write(page(s))
    open(os.path.join(ROOT, "docs", ".nojekyll"), "w").close()
    rp = os.path.join(ROOT, "README.md")
    text = open(rp, encoding="utf-8").read()
    pat = re.compile(re.escape(START) + r".*?" + re.escape(END), re.S)
    if not pat.search(text):
        raise SystemExit("README markers missing")
    open(rp, "w", encoding="utf-8").write(pat.sub(lambda m: readme_block(s), text))
    print("clean:", s["feeds"]["clean"]["verdict"], "| dirty:", s["feeds"]["dirty"]["verdict"], "| expectation met:", s["expectation_met"])
    return 0 if s["expectation_met"] else 1


if __name__ == "__main__":
    sys.exit(main())
