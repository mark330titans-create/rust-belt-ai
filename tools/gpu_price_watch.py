#!/usr/bin/env python3
"""Weekly GPU price snapshot for chapter 4 (docs/04-gpus.md).

Parses saved eBay search pages (markdown text, one file per card) and writes:

  data/gpu-prices.json          latest snapshot, for scripts and agents
  data/gpu-prices-history.csv   one row per card per run, appended
  docs/04-gpus.md               the block between the gpu-prices markers

It does not fetch anything. Save each search page yourself (any tool that returns
the page as markdown with link URLs kept), then run:

  python3 tools/gpu_price_watch.py --root . p100=p100.md p40=p40.md v100_16=v100_16.md ...

Search URLs for each card are printed by --urls.

What it records is the Buy It Now ask plus listed delivery, not what cards sold for.
Scraped text is treated as untrusted: nothing from a listing title is written out.
The output holds numbers, a fixed condition label, a fixed country label and an
item link rebuilt from the numeric item id.

Exit codes: 0 ok (or nothing changed), 2 bad input, 3 a price moved more than the
sanity limit since last week, so nothing was written and a human should look.
"""
import argparse
import csv
import datetime
import json
import os
import re
import statistics
import sys

START = "<!-- gpu-prices:start -->"
END = "<!-- gpu-prices:end -->"
JUMP_LIMIT = 0.35        # refuse to write if a floor moves more than 35% in a week
MIN_LISTINGS = 3         # fewer than this and the card keeps last week's numbers

# Words that make a listing something other than a working card.
COMMON_EXCLUDE = (
    r"\bs[xm]{2}2?\b|sxm|to\s*pc[i]?e|adapter\s*(board|card)|adapter\s*2u|"
    r"water|cooler|cooling|heat\s?sink|heatsink|blower|\bfan\b|shroud\s*only|duct|bracket\s*only|"
    r"for parts|parts only|not working|untested|as.is|broken|"
    r"\blot of\b|\bmining\b|\bcmp\b|laptop|\bmxm\b|workstation|\bserver\b|\bpc\b|desktop|system"
)

CARDS = {
    "p100": dict(
        label="Tesla P100 16 GB (PCIe)",
        query="Tesla P100 16GB -SXM2 -SMX2 -adapter -SXM -V100 -water -cooler",
        require=r"p100", min_price=70, max_price=600,
        exclude=COMMON_EXCLUDE + r"|p40|\bk80\b|\bm40\b|\bp4\b|v100|a100",
    ),
    "p40": dict(
        label="Tesla P40 24 GB",
        query="Tesla P40 24GB -SXM2 -adapter -water -cooler -P100 -K80 -M40",
        require=r"p40", min_price=70, max_price=700,
        exclude=COMMON_EXCLUDE + r"|p100|\bk80\b|\bm40\b|\bp4\b|v100",
    ),
    "v100_16": dict(
        label="Tesla V100 16 GB (PCIe)",
        query="Tesla V100 16GB PCIe -SXM2 -SMX2 -adapter -SXM -water -cooler -P100",
        require=r"v100", min_price=120, max_price=1200,
        exclude=COMMON_EXCLUDE + r"|32\s?gb|v100s|p100",
    ),
    "v100_32": dict(
        label="Tesla V100 32 GB (PCIe)",
        query="Tesla V100 32GB PCIe -SXM2 -SMX2 -adapter -SXM -water -cooler",
        require=r"v100", min_price=250, max_price=2500,
        exclude=COMMON_EXCLUDE + r"|16\s?gb|p100",
    ),
    "gtx1070": dict(
        label="GeForce GTX 1070 8 GB",
        query="GeForce GTX 1070 8GB graphics card -fan -cooling -cooler -laptop -mobile -ti -replacement",
        require=r"1070", min_price=40, max_price=400,
        exclude=COMMON_EXCLUDE + r"|1070\s?ti|1080|1060|1660|\blot\b|\bx\s?[2-9]\b|\bqty\b",
    ),
    "m40": dict(
        label="Tesla M40 24 GB",
        query="Tesla M40 24GB -SXM2 -adapter -water -cooler -K80 -P100 -P40 -P4 -M4000",
        require=r"m40", min_price=50, max_price=400,
        exclude=COMMON_EXCLUDE + r"|p100|p40|\bk80\b|\bp4\b|t4|v100|a100|m4000|m4\b",
    ),
    "m4": dict(
        label="Tesla M4 8 GB",
        query="Tesla M4 8GB -M4000 -M40 -adapter -water -cooler",
        require=r"\bm4\b", min_price=30, max_price=250,
        exclude=COMMON_EXCLUDE + r"|m40|m4000|\bk80\b|\bp4\b|t4|p100|p40|v100",
    ),
    "p4": dict(
        label="Tesla P4 8 GB",
        query="Tesla P4 8GB -P4000 -P40 -P100 -adapter -water -cooler",
        require=r"\bp4\b", min_price=30, max_price=300,
        exclude=COMMON_EXCLUDE + r"|p40|p100|p4000|t4|\bk80\b|m40|m4\b|v100",
    ),
    "t4": dict(
        label="Tesla T4 16 GB",
        query="Tesla T4 16GB -adapter -water -cooler -P4 -P40 -P100",
        require=r"t4", min_price=60, max_price=600,
        exclude=COMMON_EXCLUDE + r"|\bp4\b|p40|p100|\bk80\b|m40|m4\b|v100",
    ),
    "p5000": dict(
        label="Quadro P5000 16 GB",
        query="Quadro P5000 16GB -adapter -water -cooler -P4000 -P40 -P100",
        require=r"p5000", min_price=100, max_price=700,
        exclude=COMMON_EXCLUDE + r"|p4000|p40|p100|t4|v100|\bk80\b|m40|m4\b",
    ),
}

ITEM_RE = re.compile(r"\[([^\]]+)\]\(https?://www\.ebay\.com/itm/(\d{9,15})[^)]*\)(.*)")
PRICE_RE = re.compile(r"\$\s?([0-9][0-9,]*(?:\.[0-9]{1,2})?)")
CONDITIONS = ("Brand New", "Open Box", "Pre-Owned", "Used", "Refurbished")


def search_url(key):
    q = CARDS[key]["query"].replace(" ", "+")
    return "https://www.ebay.com/sch/i.html?_nkw=%s&_sop=15&LH_BIN=1&_udlo=%d&_ipg=60" % (
        q, CARDS[key]["min_price"])


def parse_page(text, key):
    cfg = CARDS[key]
    body = text.split("## Results", 1)[1] if "## Results" in text else text
    out, seen = [], set()
    for line in body.splitlines():
        m = ITEM_RE.search(line)
        if not m:
            continue
        title, item, rest = m.group(1), m.group(2), m.group(3)
        if item in seen or item == "123456":
            continue
        seen.add(item)
        if not re.search(cfg["require"], title, re.I):
            continue
        if re.search(cfg["exclude"], title, re.I) or re.search(
                r"parts only|for parts|not working", rest[:120], re.I):
            continue
        pm = PRICE_RE.search(rest)
        if not pm:
            continue
        # "$134.96 to $365.98" is a multi-variant listing: the floor config is not
        # the card in the title. Drop it.
        after = rest[pm.end():pm.end() + 14]
        if re.match(r"\s*to\s*\$", after):
            continue
        price = float(pm.group(1).replace(",", ""))
        if not (cfg["min_price"] <= price <= cfg["max_price"]):
            continue
        ship = 0.0
        shipping_known = False
        sm = re.search(r"\+\s?\$\s?([0-9][0-9,]*(?:\.[0-9]{1,2})?)\s*delivery", rest)
        if sm:
            ship, shipping_known = float(sm.group(1).replace(",", "")), True
        elif re.search(r"free\s+delivery", rest, re.I):
            shipping_known = True
        cond = next((c for c in CONDITIONS if c.lower() in rest[:pm.start()].lower()), "Unspecified")
        loc = re.search(r"Located in\s+(.{0,24})", rest)
        if not loc:
            where = "unknown"
        elif loc.group(1).startswith("United States"):
            where = "United States"
        elif loc.group(1).startswith("China"):
            where = "China"
        elif loc.group(1).startswith("Hong Kong"):
            where = "Hong Kong"
        else:
            where = "elsewhere"
        sold = re.search(r"(\d[\d,]*)\+?\s+sold", rest)
        out.append(dict(
            item=item, price=round(price, 2), shipping=round(ship, 2),
            shipping_known=shipping_known, delivered=round(price + ship, 2),
            condition=cond, ships_from=where,
            sold=int(sold.group(1).replace(",", "")) if sold else None,
            best_offer=bool(re.search(r"or\s+best\s+offer", rest, re.I)),
        ))
    return out


def summarize(listings):
    ls = sorted(listings, key=lambda x: x["delivered"])
    low = ls[:5]
    return dict(
        listings=len(ls),
        floor_delivered=ls[0]["delivered"],
        median_cheapest5=round(statistics.median(x["delivered"] for x in low), 2),
        cheapest=[dict(
            url="https://www.ebay.com/itm/" + x["item"], delivered=x["delivered"],
            price=x["price"], shipping=x["shipping"], condition=x["condition"],
            ships_from=x["ships_from"], sold=x["sold"], best_offer=x["best_offer"],
        ) for x in ls[:3]],
    )


def money(v):
    return "$%s" % format(round(v), ",")


def render_block(snap):
    d = snap["date"]
    rows = ["| Card | Cheapest delivered | Median of 5 cheapest | Listings | Cheapest listing |",
            "|---|---|---|---|---|"]
    for key, c in snap["cards"].items():
        if c.get("stale"):
            rows.append("| %s | no clean listings this week (last: %s on %s) | | | |" % (
                CARDS[key]["label"], money(c["floor_delivered"]), c.get("as_of", "?")))
            continue
        top = c["cheapest"][0]
        note = "%s, %s%s" % (top["condition"], ("ships from " + top["ships_from"]) if top["ships_from"] not in ("unknown", "elsewhere") else "location " + top["ships_from"],
                                          ", best offer" if top["best_offer"] else "")
        rows.append("| %s | %s | %s | %d | [%s](%s) |" % (
            CARDS[key]["label"], money(c["floor_delivered"]), money(c["median_cheapest5"]),
            c["listings"], note, top["url"]))
    return "\n".join([
        START,
        "_Updated automatically, last run %s. Asks (Buy It Now plus listed delivery), not sold prices. "
        "Multi-variant price ranges, adapter boards, parts-only and accessory listings are filtered out. "
        "Machine-readable copy: [`data/gpu-prices.json`](../data/gpu-prices.json); history: "
        "[`data/gpu-prices-history.csv`](../data/gpu-prices-history.csv)._" % d,
        "",
        *rows,
        END,
    ])


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("pages", nargs="*", help="card=path pairs, card in: " + ", ".join(CARDS))
    ap.add_argument("--root", default=".")
    ap.add_argument("--date", default=datetime.date.today().isoformat())
    ap.add_argument("--urls", action="store_true", help="print the search URL for each card and exit")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    if a.urls:
        for k in CARDS:
            print(k, search_url(k))
        return 0

    jpath = os.path.join(a.root, "data", "gpu-prices.json")
    prev = json.load(open(jpath)) if os.path.exists(jpath) else {"cards": {}}
    snap = {"date": a.date, "source": "eBay Buy It Now asks, US site",
            "note": "Asks plus listed delivery, not sold prices.", "cards": {}}
    problems = []
    for pair in a.pages:
        if "=" not in pair:
            print("bad argument %r, want card=path" % pair, file=sys.stderr)
            return 2
        key, path = pair.split("=", 1)
        if key not in CARDS:
            print("unknown card %r" % key, file=sys.stderr)
            return 2
        text = open(path, encoding="utf-8", errors="replace").read()
        ls = parse_page(text, key)
        last = prev["cards"].get(key)
        if len(ls) < MIN_LISTINGS:
            if last:
                snap["cards"][key] = dict(last, stale=True, as_of=last.get("as_of", prev.get("date")))
            problems.append("%s: only %d clean listings, kept last week's numbers" % (key, len(ls)))
            continue
        s = summarize(ls)
        s["as_of"] = a.date
        if last and not last.get("stale"):
            move = abs(s["floor_delivered"] - last["floor_delivered"]) / last["floor_delivered"]
            if move > JUMP_LIMIT:
                print("HOLD %s: floor moved %.0f%% (%s -> %s). Nothing written; check by hand." % (
                    key, move * 100, money(last["floor_delivered"]), money(s["floor_delivered"])),
                    file=sys.stderr)
                return 3
        snap["cards"][key] = s
    for key in CARDS:                       # cards not passed this run keep their last values
        if key not in snap["cards"] and key in prev["cards"]:
            snap["cards"][key] = prev["cards"][key]
    if not snap["cards"]:
        print("no cards parsed", file=sys.stderr)
        return 2

    block = render_block(snap)
    print(block)
    for p in problems:
        print("NOTE", p, file=sys.stderr)
    if a.dry_run:
        return 0

    os.makedirs(os.path.join(a.root, "data"), exist_ok=True)
    with open(jpath, "w") as fh:
        json.dump(snap, fh, indent=2)
        fh.write("\n")
    hpath = os.path.join(a.root, "data", "gpu-prices-history.csv")
    new = not os.path.exists(hpath)
    have = set()
    if not new:
        with open(hpath, newline="") as fh:
            have = {(r[0], r[1]) for r in csv.reader(fh) if len(r) > 1}
    with open(hpath, "a", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        if new:
            w.writerow(["date", "card", "floor_delivered", "median_cheapest5", "listings"])
        for key, c in snap["cards"].items():
            if not c.get("stale") and (a.date, key) not in have:
                w.writerow([a.date, key, c["floor_delivered"], c["median_cheapest5"], c["listings"]])
    cpath = os.path.join(a.root, "docs", "04-gpus.md")
    doc = open(cpath).read()
    if START not in doc or END not in doc:
        print("markers missing in %s" % cpath, file=sys.stderr)
        return 2
    pre, rest = doc.split(START, 1)
    _, post = rest.split(END, 1)
    open(cpath, "w").write(pre + block + post)
    return 0


if __name__ == "__main__":
    sys.exit(main())
