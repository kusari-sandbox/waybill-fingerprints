"""Check `cpe/` against its evidence (waybill spec 1967).

Usage (from the repository root):
    python3 -I -B scripts/check_cpe.py [--root <dir>]

`cpe/<slug>.json` gives the NVD vendor and product pairs for the
`pkg:generic` component named <slug>. A wrong pair fails silently: a CPE
matcher finds nothing, which looks the same as a clean component. So a pair
is here only with a recorded observation of NVD's dictionary, and this
checks the record. It makes no network call.

Fails when:
- `index.json` is not format 1, is not sorted by slug, repeats a slug, or
  does not list exactly the files present; or a file's slug is not its name;
- an entry or a pair has a field other than the schema's, or lacks one;
- an entry repeats a pair, or a pair does not form a CPE 2.3 name;
- `dictionary_entries` is not a positive integer, or differs from the count
  its `dictionary_evidence` file holds for the pair;
- `observed` is not a date, or an evidence file is missing;
- a pair in two entries carries different evidence;
- a product has no `=== <product> (` title query in its `title_evidence`;
- a vendor measured to differ from the component name (`NVD_VENDOR`) is
  gone, or the name is used as the vendor;
- a file holds vulnerability data: a field, an advisory identifier or a
  count of them;
- a rejected name (`measurements/cpe/rejected.json`) has an entry;
- a name is one library's slug, or a component's in `cpe/`, and another
  library's name in `libraries/` or `symbols/`: waybill looks a component
  up by its own name first, then by the one library that lists the name.

`measurements/cpe/mutations.py` breaks the data one rule at a time and
watches this fail.
"""

import argparse
import collections
import datetime
import json
import pathlib
import re
import sys

ENTRY_FIELDS = {"slug", "pairs"}
PAIR_FIELDS = ("vendor", "product", "dictionary_entries", "observed", "dictionary_evidence", "title_evidence")
SLUG = re.compile(r"^[a-z0-9][a-z0-9.+-]*$")
# One CPE 2.3 component with nothing to escape. Every pair so far fits; a
# pair that needs escaping needs this widened, and waybill's reader checked.
COMPONENT = re.compile(r"^[a-z0-9][a-z0-9._-]*$")
# Rows a later edit is most likely to "correct" to (name, name), which NVD
# does not have (waybill milestone 1375).
NVD_VENDOR = {"bash": "gnu", "expat": "libexpat_project", "libxml2": "xmlsoft", "brotli": "google",
              "gawk": "fossies", "compiler-rt": "llvm"}
VULNERABILITY = [
    ("a vulnerability field", re.compile(r'(?i)"(cves?|advisor\w*|vuln\w*)"\s*:')),
    ("an advisory identifier", re.compile(r"(?i)\b(cve|ghsa|osv)-\d")),
    ("a vulnerability count", re.compile(r"(?i)\b\d+\s+(cves?|advisories|vulnerabilities)\b")),
]


def dictionary_counts(text):
    """{(vendor, product): entries}, read by the file's own header; `#` lines are not rows."""
    header, out = None, {}
    for line in text.splitlines():
        if line.startswith("# product\t"):
            header = line[2:].split("\t")
            continue
        if not line or line.startswith("#") or header is None:
            continue
        rec = dict(zip(header, line.split("\t")))
        n = rec.get("dictionary-entries", "")
        if "vendor" in rec and n.isdigit():
            out[(rec["vendor"], rec["product"])] = int(n)
    return out


def names_by_library(root):
    names = collections.defaultdict(set)
    for d in ("libraries", "symbols"):
        for f in sorted((root / d).glob("*.json")):
            if f.name == "index.json":
                continue
            j = json.loads(f.read_text())
            names[j["slug"]] |= set(j.get("names", []))
    return names


def check(root):
    fails = []
    fail = fails.append
    cpe = root / "cpe"
    index = json.loads((cpe / "index.json").read_text())
    if set(index) != {"version", "entries"} or index.get("version") != 1:
        return ["cpe/index.json: not {version: 1, entries}"], {}
    listed = [e.get("slug") for e in index["entries"]]
    if listed != sorted(listed):
        fail("cpe/index.json: entries are not sorted by slug")
    for slug, n in collections.Counter(listed).items():
        if n > 1:
            fail(f"cpe/index.json: {slug} is listed {n} times")
    for e in index["entries"]:
        if set(e) != {"slug", "path"} or e["path"] != f"{e['slug']}.json" or not SLUG.match(e["slug"]):
            fail(f"cpe/index.json: bad line {e}")
    present = sorted(f.stem for f in cpe.glob("*.json") if f.name != "index.json")
    for slug in sorted(set(listed) - set(present)):
        fail(f"cpe/index.json lists {slug}, which has no file")
    for slug in sorted(set(present) - set(listed)):
        fail(f"cpe/{slug}.json is not in index.json")
    for f in sorted(cpe.iterdir()):
        if f.suffix != ".json":
            fail(f"cpe/{f.name}: not an entry file")

    rejected = json.loads((root / "measurements/cpe/rejected.json").read_text())["rejected"]
    evidence, shared, pairs, files = {}, {}, 0, 0

    def read(path):
        if path not in evidence:
            f = root / path
            evidence[path] = f.read_text() if isinstance(path, str) and path and f.is_file() else None
        return evidence[path]

    for slug in present:
        where = f"cpe/{slug}.json"
        text = (cpe / f"{slug}.json").read_text()
        for what, pat in VULNERABILITY:
            for i, line in enumerate(text.splitlines(), 1):
                if pat.search(line):
                    fail(f"{where} line {i} holds {what}: {line.strip()}")
        e = json.loads(text)
        files += 1
        if set(e) != ENTRY_FIELDS:
            fail(f"{where}: fields {sorted(e)} are not {sorted(ENTRY_FIELDS)}")
            continue
        if e["slug"] != slug:
            fail(f"{where}: slug is {e['slug']}")
        if slug in rejected:
            fail(f"{where}: {slug} is a rejected name. {rejected[slug]['reason']}")
        if not isinstance(e["pairs"], list) or not e["pairs"]:
            fail(f"{where}: no pairs")
            continue
        seen = set()
        for p in e["pairs"]:
            if not isinstance(p, dict) or set(p) != set(PAIR_FIELDS):
                fail(f"{where}: pair fields {sorted(p) if isinstance(p, dict) else p} are not {sorted(PAIR_FIELDS)}")
                continue
            pairs += 1
            key = (p["vendor"], p["product"])
            name = f"{where}: {p['vendor']}:{p['product']}"
            if key in seen:
                fail(f"{name} is listed twice")
            seen.add(key)
            if not all(isinstance(v, str) and COMPONENT.match(v) for v in key):
                fail(f"{name} does not form a CPE 2.3 name")
            n = p["dictionary_entries"]
            if type(n) is not int or n < 1:
                fail(f"{name} has dictionary_entries {n!r}: a pair NVD's dictionary lacks can only ever match nothing. "
                     f"Probe it with scripts/probe-cpe-dictionary.sh {p['vendor']}:{p['product']}")
            try:
                datetime.date.fromisoformat(p["observed"])
                if not re.match(r"^\d{4}-\d{2}-\d{2}$", p["observed"]):
                    raise ValueError
            except (TypeError, ValueError):
                fail(f"{name} has observed {p['observed']!r}, not a YYYY-MM-DD date")
            for field in ("dictionary_evidence", "title_evidence"):
                if read(p[field]) is None:
                    fail(f"{name} names {field} {p[field]!r}, which is not a committed file")
            d = read(p["dictionary_evidence"])
            if d is not None:
                have = dictionary_counts(d).get(key)
                if have != n:
                    fail(f"{name} records {n!r} dictionary entries, but {p['dictionary_evidence']} holds {have}")
            t = read(p["title_evidence"])
            if t is not None and f"=== {p['product']} (" not in t:
                fail(f"{name}: {p['title_evidence']} has no `=== {p['product']} (` title query. An entry count "
                     f"says a pair exists, not that it is the same software")
            record = (n, p["observed"], p["dictionary_evidence"])
            if shared.setdefault(key, (record, slug))[0] != record:
                fail(f"{name} is recorded differently in cpe/{shared[key][1]}.json")
        if slug in NVD_VENDOR:
            vendors = [p.get("vendor") for p in e["pairs"] if isinstance(p, dict)]
            if NVD_VENDOR[slug] not in vendors:
                fail(f"{where}: vendor {NVD_VENDOR[slug]} is gone; NVD does not file {slug} under its own name")
            if slug in vendors:
                fail(f"{where}: vendor {slug} is the component name, which NVD does not have")
    for slug, vendor in NVD_VENDOR.items():
        if slug not in present:
            fail(f"cpe/{slug}.json is gone; its vendor {vendor} was measured")

    names = names_by_library(root)
    slugs = set(names) | set(present)
    for lib, ns in sorted(names.items()):
        for n in sorted(ns - {lib}):
            if n in slugs:
                fail(f"{n} is a name of {lib} and also the slug of another library or cpe/ entry")
    counts = {"entries": files, "pairs": pairs, "distinct pairs": len(shared), "evidence files": sum(1 for v in evidence.values() if v is not None),
              "libraries with names": len(names), "rejected names": len(rejected)}
    return fails, counts


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=".")
    a = ap.parse_args()
    fails, counts = check(pathlib.Path(a.root))
    for f in fails:
        print(f"FAIL: {f}", file=sys.stderr)
    if fails:
        return 1
    if not counts["entries"] or not counts["pairs"]:
        print("FAIL: cpe/ has no entries", file=sys.stderr)
        return 1
    print("ok: " + ", ".join(f"{v} {k}" for k, v in counts.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
