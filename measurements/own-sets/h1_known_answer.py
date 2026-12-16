"""Known answer for the derivation: spec 1963's three libcrypto sets (issue #5).

Usage (from the repository root):
    python3 -I -B measurements/own-sets/h1_known_answer.py

`h1_known_answer.json` holds the libcrypto builds waybill's spec 1963 learned
from and the own sets its `h1.py` learned from them: 560 symbols for OpenSSL,
76 for LibreSSL, 542 for BoringSSL. This gives `scripts/derive_symbols.py`'s
`own()` the same builds, found in `observations/index.json` by where the
census saw them, and compares the sets name for name.

Exits 1 when a build is not in the observations or a set differs.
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


def main():
    known = json.loads((HERE / "h1_known_answer.json").read_text())
    at = {}
    for r in json.loads(pathlib.Path("observations/index.json").read_text())["files"]:
        for s in r["seen"]:
            at[f"{s['root']}:{s['path']}"] = r
    status, builds = 0, collections.defaultdict(dict)
    for b in known["builds"]:
        r = at.get(b["file"])
        if r is None or r["role"] != "build" or r["file"] != "libcrypto" or r["entry"] != b["fork"]:
            print(f"FAIL: {b['file']} ({b['fork']} {b['version']}) is not a libcrypto build in the observations")
            status = 1
            continue
        builds[b["fork"]][r["sha256"]] = {"sha256": r["sha256"]}
    if status:
        return status
    entries = {fork: {"symbols": [{"file": "libcrypto", "builds": list(bs.values())}]} for fork, bs in builds.items()}
    lists = ds.all_lists(entries)
    for fork, want in sorted(known["learned_crypto_sets"].items()):
        got = ds.own(entries, fork, "libcrypto", lists)
        same = got == frozenset(want)
        print(f"{fork}: {len(builds[fork])} distinct builds, derived {len(got)}, spec 1963 learned {len(want)}: "
              f"{'identical' if same else 'DIFFERENT'}")
        status |= not same
    return status


if __name__ == "__main__":
    sys.exit(main())
