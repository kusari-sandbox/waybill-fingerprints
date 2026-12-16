#!/usr/bin/env python3
"""Derive and check the own symbol sets in `symbols/` (waybill spec 1963).

Usage (from the repository root):
    python3 -I -B scripts/derive_symbols.py            # check; exit 1 on any difference
    python3 -I -B scripts/derive_symbols.py --write    # regenerate every derived `defined`

`symbols/<slug>.json` holds an entry's symbol sets, one per library file. A
set's `defined` is the entry's own symbols for that file:

    the symbols every build in the set's `builds` defines,
    minus every symbol any build of any other entry defines.

Each build names a symbol list, `observations/symbols/<sha256>.txt`, by the
SHA-256 of the binary it was read from. A set with a `curated` block is not
derived: its `defined` was chosen by hand, and its builds, if any, only take
part in other entries' subtraction.

`symbols/index.json` lists the entry files: `--write` regenerates it, and
the check fails when it is not exactly the files present, in slug order.

The check fails when:
- a derived `defined` differs from what its builds give, or is empty;
- two entries' sets share a symbol;
- a build's list is missing, or one binary is listed under two entries;
- a file's name and its `slug` disagree.

It reads nothing but these files, so it needs no network.
"""

import argparse
import json
import pathlib
import sys

SYMBOLS = pathlib.Path("symbols")
LISTS = pathlib.Path("observations/symbols")


def load_entries(directory=SYMBOLS):
    return {p.stem: json.loads(p.read_text()) for p in sorted(pathlib.Path(directory).glob("*.json"))
            if p.name != "index.json"}


def index_of(entries):
    return {"version": 1, "entries": [{"slug": slug, "path": f"{slug}.json"} for slug in sorted(entries)]}


def read_list(sha, lists=LISTS):
    return frozenset((pathlib.Path(lists) / f"{sha}.txt").read_text().split("\n")) - {""}


def all_lists(entries, lists=LISTS):
    return {b["sha256"]: read_list(b["sha256"], lists)
            for e in entries.values() for s in e["symbols"] for b in s["builds"]}


def own(entries, slug, file, lists, leave_out=frozenset()):
    """The own symbols of `slug`'s `file`, or None when no build of it is left."""
    mine = [lists[b["sha256"]] for s in entries[slug]["symbols"] if s["file"] == file and "curated" not in s
            for b in s["builds"] if b["sha256"] not in leave_out]
    if not mine:
        return None
    rest = set()
    for other, e in entries.items():
        if other != slug:
            for s in e["symbols"]:
                for b in s["builds"]:
                    if b["sha256"] not in leave_out:
                        rest |= lists[b["sha256"]]
    return frozenset.intersection(*mine) - rest


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    entries = load_entries()
    if not entries:
        print("FAIL: no entry in symbols/", file=sys.stderr)
        return 1
    problems, owner_of_build = [], {}
    for slug, e in entries.items():
        if e.get("slug") != slug:
            problems.append(f"symbols/{slug}.json: slug is {e.get('slug')!r}")
        for s in e["symbols"]:
            for b in s["builds"]:
                if not (LISTS / f"{b['sha256']}.txt").is_file():
                    problems.append(f"{slug} {s['file']}: no symbol list for build {b['sha256']}")
                elif owner_of_build.setdefault(b["sha256"], slug) != slug:
                    problems.append(f"build {b['sha256']} is listed under {owner_of_build[b['sha256']]} and {slug}")
    index = SYMBOLS / "index.json"
    if a.write:
        index.write_text(json.dumps(index_of(entries), indent=2) + "\n")
    elif not index.is_file() or json.loads(index.read_text()) != index_of(entries):
        problems.append("symbols/index.json does not list exactly the entry files present, in slug order")
    if problems:
        print("\n".join("FAIL: " + p for p in problems), file=sys.stderr)
        return 1
    lists = all_lists(entries)

    derived = curated = 0
    for slug, e in entries.items():
        changed = False
        for s in e["symbols"]:
            if "curated" in s:
                curated += 1
                continue
            derived += 1
            got = sorted(own(entries, slug, s["file"], lists) or ())
            if not got:
                problems.append(f"{slug} {s['file']}: its builds give no own symbol")
            if got != s["defined"]:
                if a.write:
                    s["defined"], changed = got, True
                else:
                    have = set(s["defined"])
                    problems.append(f"{slug} {s['file']}: defined differs from its builds: "
                                    f"{len(have - set(got))} to remove, {len(set(got) - have)} to add")
        if changed:
            (SYMBOLS / f"{slug}.json").write_text(json.dumps(e, indent=1) + "\n")

    where = {}
    for slug, e in entries.items():
        for s in e["symbols"]:
            for name in s["defined"]:
                first = where.setdefault(name, slug)
                if first != slug:
                    problems.append(f"{first} and {slug} both list {name}")
    if problems:
        print("\n".join("FAIL: " + p for p in problems), file=sys.stderr)
        return 1
    print(f"ok: {len(entries)} entries, {derived} derived sets regenerated from {len(lists)} builds, "
          f"{curated} curated sets, no symbol shared between entries")
    return 0


if __name__ == "__main__":
    sys.exit(main())
