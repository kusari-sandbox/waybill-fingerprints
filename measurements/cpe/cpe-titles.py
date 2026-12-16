#!/usr/bin/env python3 -I
"""Read the titles NVD's CPE dictionary gives a product name, per vendor.

Usage:  python3 -I -B measurements/cpe/cpe-titles.py <product> ... >> <title evidence file>

One dictionary query per name with the vendor wildcarded, first 60 entries.
Prints `=== <name> (<total> entries) ===`, then the first title seen under
each vendor. The titles decide whether a pair is this software or a
namesake; `title_evidence` in `cpe/` cites the file this output is kept in.
From kusari-oss/waybill at f7772d3b
(specs/1375-generic-cpe-table/measurements/cpe-titles.py), unchanged below
this header. Requests are 7 s apart: unauthenticated NVD allows 5 per 30 s.
"""
import json, sys, time, urllib.parse, urllib.request
BASE = "https://services.nvd.nist.gov/rest/json/cpes/2.0"
first = True
for name in sys.argv[1:]:
    if not first: time.sleep(7)
    first = False
    url = f"{BASE}?{urllib.parse.urlencode({'cpeMatchString': f'cpe:2.3:a:*:{name}', 'resultsPerPage': 60})}"
    try:
        with urllib.request.urlopen(url, timeout=45) as r:
            d = json.load(r)
    except Exception as e:
        print(f"{name}\tERR\t{type(e).__name__}"); continue
    seen = {}
    for p in d.get("products", []):
        v = p["cpe"]["cpeName"].split(":")[3]
        t = (p["cpe"].get("titles") or [{}])[0].get("title", "")
        seen.setdefault(v, t)
    print(f"=== {name} ({d.get('totalResults')} entries) ===")
    for v, t in seen.items():
        print(f"    {v:28} {t[:72]}")
