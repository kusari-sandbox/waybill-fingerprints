#!/usr/bin/env python3
"""Derive and check an entry's `versions` from upstream's symbol ledgers (waybill spec 1963, section 5).

Usage (from the repository root):
    python3 -I -B scripts/derive_versions.py            # check; exit 1 on any difference
    python3 -I -B scripts/derive_versions.py --write    # regenerate

`versions` says, for one library file, what each release series exports as
the symbols it added and removed over the series before it. It is derived
from the ledgers in `observations/ledgers/<slug>/`, one per series, each the
upstream file at the series' last release (`index.json` there gives tag,
commit and SHA-256). A series' exported set is every name whose ledger
status begins `EXIST`.

Only OpenSSL has `versions`: its symbols place a build in one release
series, and zlib's do not (spec 1963, design note section 5).

The check fails when a ledger's SHA-256 is not the one indexed, or when the
committed `versions` differs from what the ledgers give.

`consistent()` is the rule the sets are for: a series is consistent with a
file when the file defines no symbol the series lacks, among symbols any
series knows, and defines at least one symbol the series added.
"""

import argparse
import hashlib
import json
import pathlib
import re
import sys

SYMBOLS = pathlib.Path("symbols")
LEDGERS = pathlib.Path("observations/ledgers")
ENTRIES = {"openssl": "libcrypto"}
NUM = re.compile(r"^(\S+)\s+(\d+)\s+(\S+)\s+(\S+)")


def series_key(s):
    return tuple(int(p) for p in s.split("."))


def exported(text):
    return {m.group(1) for m in map(NUM.match, text.splitlines()) if m and m.group(4).startswith("EXIST")}


def derive(slug, file):
    index = json.loads((LEDGERS / slug / "index.json").read_text())["ledgers"]
    series, prev = [], set()
    for led in sorted(index, key=lambda l: series_key(l["series"])):
        raw = (LEDGERS / slug / led["path"]).read_bytes()
        if hashlib.sha256(raw).hexdigest() != led["sha256"]:
            raise SystemExit(f"FAIL: {led['path']} is not the ledger indexed (SHA-256 differs)")
        cur = exported(raw.decode())
        series.append({"series": led["series"], "tag": led["tag"], "ledger_sha256": led["sha256"],
                       "added": sorted(cur - prev), "removed": sorted(prev - cur)})
        prev = cur
    return {"file": file, "series": series}


def sets(versions):
    """series -> (exported set, symbols added over the series before)."""
    out, cur = {}, set()
    for s in versions["series"]:
        cur = (cur | set(s["added"])) - set(s["removed"])
        out[s["series"]] = (frozenset(cur), frozenset(s["added"]))
    return out


def consistent(versions, defined):
    by = sets(versions)
    known = frozenset().union(*(e for e, _ in by.values()))
    d = frozenset(defined) & known
    return [s for s, (e, added) in by.items() if d <= e and d & added]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    status = 0
    for slug, file in ENTRIES.items():
        path = SYMBOLS / f"{slug}.json"
        entry = json.loads(path.read_text())
        got = derive(slug, file)
        if entry.get("versions") != got:
            if a.write:
                entry["versions"] = got
                path.write_text(json.dumps(entry, indent=1) + "\n")
            else:
                print(f"FAIL: symbols/{slug}.json: versions differs from what the ledgers give", file=sys.stderr)
                status = 1
                continue
        print(f"ok: {slug} {file}: {len(got['series'])} series, "
              + ", ".join(f"{s['series']} +{len(s['added'])} -{len(s['removed'])}" for s in got["series"]))
    return status


if __name__ == "__main__":
    sys.exit(main())
