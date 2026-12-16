"""Write `symbols/<slug>.json` from the observations and waybill's records (issue #5).

Usage (from the repository root):
    python3 -I -B measurements/own-sets/make_entries.py
    python3 -I -B scripts/derive_symbols.py --write

- A fork entry (OpenSSL, LibreSSL, BoringSSL) gets one derived set per
  library file, listing every build `observations/index.json` has of it.
  `defined` is left for `derive_symbols.py --write` to fill. `min_share` is
  0.5, inside the measured gap (`README.md`), except where `MIN_SHARE` says
  otherwise.
- Each of waybill's records (`records.json`: 7 built-in, 15 bundled) becomes
  a curated set, its symbols unchanged and its `min_share` its own ratio,
  `required` over the number of symbols, rounded down to four places. The
  builds observed for its library are listed per library file, so a record
  whose library ships two files gets one set for each.
- An entry with no file in `libraries/` gets `names`: the names its bundled
  record lists (`record_names`), which installed-library records give the
  library. An entry with a `libraries/` file takes its names from there,
  and adds the pkg-config modules `names.json` lists for it: waybill takes a
  library's names from both files.
- The built-in `openssl` record is not carried over: the OpenSSL entry's
  derived sets replace it (waybill spec 1963, design note section 8).
"""

import collections
import json
import math
import pathlib
import sys

HERE = pathlib.Path(__file__).parent
FORKS = ("openssl", "libressl", "boringssl")
RECORD_SLUG = {"libcurl": "curl"}
DEFAULT_FILE = {"curl": "libcurl", "zlib": "libz", "sqlite": "libsqlite3", "numactl": "libnuma"}
# LibreSSL's libssl has 4 own symbols, and every LibreSSL file measured defines
# all 4 (margins.md): at 0.5, two symbols alone would make a file a candidate.
MIN_SHARE = {("libressl", "libssl"): 1.0}
SOURCE_FILE = {"built-in": "symbol_fingerprint.rs", "bundled": "bundled_fingerprints.rs"}


def build(r):
    return {"version": r["version"], "package": r["package"], "sha256": r["sha256"],
            "format": r["format"], "identity": r["identity"]}


def main():
    index = json.loads(pathlib.Path("observations/index.json").read_text())["files"]
    records = json.loads((HERE / "records.json").read_text())
    builds = collections.defaultdict(lambda: collections.defaultdict(list))
    for r in index:
        if r["role"] == "build":
            builds[r["entry"]][r["file"]].append(build(r))
    entries = {}
    for slug in FORKS:
        entries[slug] = {"slug": slug, "symbols": [
            {"file": f, "defined": [], "min_share": MIN_SHARE.get((slug, f), 0.5), "builds": b} for f, b in sorted(builds[slug].items())]}
    for rec in records["records"]:
        if rec["source"] == "external" or (rec["source"], rec["slug"]) == ("built-in", "openssl"):
            continue
        slug = RECORD_SLUG.get(rec["slug"], rec["slug"])
        curated = {"record": f"{rec['source']} {rec['slug']}",
                   "waybill_file": SOURCE_FILE[rec["source"]],
                   "waybill_file_sha256": records["sources"][SOURCE_FILE[rec["source"]]],
                   "required": rec["required"]}
        if rec.get("provenance"):
            curated["upstream"] = rec["provenance"]
        files = builds.get(slug) or {DEFAULT_FILE.get(slug, slug if slug.startswith("lib") else "lib" + slug): []}
        share = math.floor(rec["required"] / len(rec["symbols"]) * 10000) / 10000
        entries[slug] = {"slug": slug}
        if rec.get("record_names") and not pathlib.Path("libraries", f"{slug}.json").is_file():
            entries[slug]["names"] = rec["record_names"]
        entries[slug]["symbols"] = [
            {"file": f, "defined": sorted(rec["symbols"]), "min_share": share, "curated": curated, "builds": b}
            for f, b in sorted(files.items())]
    for slug, n in json.loads((HERE / "names.json").read_text())["names"].items():
        if "names" in entries[slug]:
            print(f"FAIL: {slug} has names from its record and from names.json", file=sys.stderr)
            return 1
        entries[slug] = {"slug": slug, "names": list(n["modules"]), "symbols": entries[slug]["symbols"]}
    out = pathlib.Path("symbols")
    out.mkdir(exist_ok=True)
    for old in out.glob("*.json"):
        if old.name == "index.json":
            continue
        # `versions` is scripts/derive_versions.py's, not derived here.
        kept = json.loads(old.read_text()).get("versions")
        if kept and old.stem in entries:
            entries[old.stem]["versions"] = kept
        old.unlink()
    for slug, e in sorted(entries.items()):
        (out / f"{slug}.json").write_text(json.dumps(e, indent=1) + "\n")
    print(f"{len(entries)} entries: {sum(len(e['symbols']) for e in entries.values())} sets, "
          f"{sum(len(s['builds']) for e in entries.values() for s in e['symbols'])} builds")
    return 0


if __name__ == "__main__":
    sys.exit(main())
