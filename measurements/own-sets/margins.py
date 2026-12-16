"""How well the own symbol sets separate libraries (issue #5).

Usage (from the repository root):
    python3 -I -B measurements/own-sets/margins.py

Reads `symbols/`, `observations/` and nothing else, and writes
`measurements/own-sets/margins.json` and `margins.md`.

1. Leave one out. For every build of a derived set, every derived set is
   learned again without that binary, and the build's share of each is
   taken: the fraction of the set's symbols it defines. A build is narrowed
   when it reaches `min_share` of a set of its own entry and of no other
   entry's. Leaving the build out is what makes this a test of an unseen
   release. Builds whose symbol list equals another build's in the set are
   counted, because an identical twin left in makes the test trivial.
2. Out of sample. The sets as committed, applied to files the learning never
   saw: tools, engines, statically linked programs, Windows libraries with no
   banner of their own, and builds that vendor a library.
3. The curated sets, against the definition of an own set: does every
   observed build of the library define every symbol, and does any build of
   another entry define one?
"""

import collections
import importlib.util
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).parent
_s = importlib.util.spec_from_file_location("derive_symbols", "scripts/derive_symbols.py")
ds = importlib.util.module_from_spec(_s)
_s.loader.exec_module(ds)


def share(symbols, own):
    return len(symbols & own) / len(own) if own else None


def twins(lists, builds):
    seen = collections.Counter(lists[b["sha256"]] for b in builds)
    return {b["sha256"] for b in builds if seen[lists[b["sha256"]]] > 1}


def main():
    entries = ds.load_entries()
    lists = ds.all_lists(entries)
    index = {r["sha256"]: r for r in json.loads(pathlib.Path("observations/index.json").read_text())["files"]}
    derived = [(slug, s) for slug, e in entries.items() for s in e["symbols"] if "curated" not in s]
    every = [(slug, s) for slug, e in entries.items() for s in e["symbols"]]

    # 1. Leave one out.
    loo, per_set = [], []
    for slug, s in derived:
        twin = twins(lists, s["builds"])
        rows = []
        for b in s["builds"]:
            out = frozenset([b["sha256"]])
            shares = {}
            for slug2, s2 in derived:
                o = ds.own(entries, slug2, s2["file"], lists, leave_out=out)
                if o:
                    shares[f"{slug2} {s2['file']}"] = (round(share(lists[b["sha256"]], o), 4), len(o), s2["min_share"], slug2)
            mine = shares.get(f"{slug} {s['file']}")
            other = max((v[0] for k, v in shares.items() if v[3] != slug), default=None)
            reached = sorted({v[3] for v in shares.values() if v[0] >= v[2]})
            rows.append({"entry": slug, "file": s["file"], "version": b["version"], "package": b["package"],
                         "sha256": b["sha256"], "twin": b["sha256"] in twin,
                         "own_set": mine[1] if mine else None, "own_share": mine[0] if mine else None,
                         "highest_other_share": other, "reached": reached,
                         "outcome": "no other build" if not mine else "narrowed" if reached == [slug] else "not narrowed"})
        loo += rows
        tested = [r for r in rows if r["own_share"] is not None]
        per_set.append({"entry": slug, "file": s["file"], "symbols": len(s["defined"]), "min_share": s["min_share"],
                        "builds": len(s["builds"]), "distinct_lists": len({lists[b["sha256"]] for b in s["builds"]}),
                        "versions": sorted({b["version"] for b in s["builds"]}),
                        "tested": len(tested), "narrowed": sum(r["outcome"] == "narrowed" for r in tested),
                        "lowest_own_share": min((r["own_share"] for r in tested), default=None),
                        "lowest_own_share_no_twin": min((r["own_share"] for r in tested if not r["twin"]), default=None),
                        "highest_other_share": max((r["highest_other_share"] for r in tested if r["highest_other_share"] is not None), default=None)})

    # 2. Out of sample.
    samples = []
    for sha, r in sorted(index.items(), key=lambda kv: (kv[1]["entry"], kv[1]["package"], kv[1]["seen"][0]["path"])):
        if r["role"] != "sample" or r["entry"] not in ("openssl", "libressl", "boringssl"):
            continue
        symbols = ds.read_list(sha, "observations/symbols") if r["symbols"] else frozenset()
        shares = {f"{slug} {s['file']}": (len(symbols & set(s["defined"])), len(s["defined"]), s["min_share"], slug) for slug, s in every}
        reached = sorted({v[3] for v in shares.values() if v[0] / v[1] >= v[2]})
        own_best = max((v[0] / v[1] for v in shares.values() if v[3] == r["entry"]), default=0)
        other_best = max(((v[0] / v[1], k) for k, v in shares.items() if v[3] != r["entry"]), default=(0, None))
        samples.append({"entry": r["entry"], "identity": r["identity"], "package": r["package"], "format": r["format"],
                        "where": f"{r['seen'][0]['root']}:{r['seen'][0]['path']}", "sha256": sha, "symbols": r["symbols"],
                        "tables": r["tables"],
                        "shares": {k: f"{v[0]}/{v[1]}" for k, v in shares.items() if v[3] == r["entry"] or v[0]},
                        "own_share": round(own_best, 4), "highest_other_share": round(other_best[0], 4),
                        "highest_other_set": other_best[1] if other_best[0] else None, "reached": reached})

    # 3. Curated sets against the definition.
    curated = []
    by_record = collections.defaultdict(list)
    for slug, s in every:
        if "curated" in s:
            by_record[(slug, s["curated"]["record"])].append(s)
    for (slug, record), sets in sorted(by_record.items()):
        defined = set(sets[0]["defined"])
        builds = [b for s in sets for b in s["builds"]]
        in_all = set(defined)
        for b in builds:
            in_all &= lists[b["sha256"]]
        foreign = collections.defaultdict(set)
        for slug2, s2 in every:
            if slug2 != slug:
                for b in s2["builds"]:
                    for name in defined & lists[b["sha256"]]:
                        foreign[name].add(slug2)
        curated.append({"entry": slug, "record": record, "symbols": len(defined), "min_share": sets[0]["min_share"],
                        "files": sorted(s["file"] for s in sets), "builds": len(builds),
                        "defined_by_every_build": len(in_all) if builds else None,
                        "missing_somewhere": sorted(defined - in_all) if builds else None,
                        "defined_by_another_entry": {k: sorted(v) for k, v in sorted(foreign.items())},
                        "own_set": (bool(builds) and in_all == defined and not foreign) if builds else None})

    out = {"sets": per_set, "leave_one_out": loo, "out_of_sample": samples, "curated": curated}
    (HERE / "margins.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")

    L = ["# Own symbol sets: margins", "", "Generated by `margins.py` from `symbols/` and `observations/`.", "",
         "## 1. Leave one out", "",
         "| entry | file | own symbols | builds | distinct lists | tested | narrowed | lowest own share | lowest, no twin | highest other share |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for p in per_set:
        L.append(f"| {p['entry']} | {p['file']} | {p['symbols']} | {p['builds']} | {p['distinct_lists']} | {p['tested']} | "
                 f"{p['narrowed']} | {p['lowest_own_share']} | {p['lowest_own_share_no_twin']} | {p['highest_other_share']} |")
    L += ["", "| entry | file | version | package | twin | own set | own share | highest other | reached | outcome |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in loo:
        L.append(f"| {r['entry']} | {r['file']} | {r['version']} | {r['package']} | {'yes' if r['twin'] else ''} | {r['own_set']} | "
                 f"{r['own_share']} | {r['highest_other_share']} | {', '.join(r['reached'])} | {r['outcome']} |")
    L += ["", "## 2. Out of sample", "",
          "| entry | identity | file | format | symbols | shares | own share | highest other | reached |", "|---|---|---|---|---|---|---|---|---|"]
    for r in samples:
        L.append(f"| {r['entry']} | {r['identity']} | `{r['where']}` ({r['package']}) | {r['format']} | {r['symbols']} | "
                 f"{', '.join(f'{k} {v}' for k, v in sorted(r['shares'].items()))} | {r['own_share']} | "
                 f"{r['highest_other_share']}{' (' + r['highest_other_set'] + ')' if r['highest_other_set'] else ''} | {', '.join(r['reached'])} |")
    L += ["", "## 3. The curated sets, against the definition of an own set", "",
          "| entry | record | symbols | builds | defined by every build | missing in some build | defined by another entry's build | own set |", "|---|---|---|---|---|---|---|---|"]
    for c in curated:
        L.append(f"| {c['entry']} | {c['record']} | {c['symbols']} | {c['builds']} | {c['defined_by_every_build']} | "
                 f"{', '.join(c['missing_somewhere'] or []) or '-'} | "
                 f"{'; '.join(k + ' (' + ', '.join(v) + ')' for k, v in c['defined_by_another_entry'].items()) or '-'} | "
                 f"{'no builds' if c['own_set'] is None else 'yes' if c['own_set'] else 'no'} |")
    (HERE / "margins.md").write_text("\n".join(L) + "\n")
    print(f"{len(per_set)} derived sets, {len(loo)} builds left out, {len(samples)} samples, {len(curated)} curated records")
    return 0


if __name__ == "__main__":
    sys.exit(main())
