"""Known answers first: does an extended census run still say what the last one did?

Usage:
    python3 -I -B measurements/own-sets/known_answers.py <baseline-artifacts> <new-artifacts> \
        [--allow <root>:<fact> ...]

Each directory holds a census-1963 run's artifacts as `gh run download`
writes them. For every file the baseline run listed, the new run must list
the same file with the same value for every fact the baseline recorded. The
new run may add files, and facts to a file.

Prints one row per job and root, then every difference. Exits 1 on any
difference, when a baseline root is missing, or when no baseline file was
compared, so an empty comparison cannot pass. `--allow <root>:<fact>` names a
fact that is meant to differ in one root; such differences are still printed,
marked `allowed`.
"""

import json
import pathlib
import sys

JOBS = ("linux", "macos", "windows")


def load(art, job):
    p = pathlib.Path(art) / f"census-1963-{job}" / f"{job}.json"
    return json.loads(p.read_text()) if p.exists() else None


def main():
    base_dir, new_dir = sys.argv[1], sys.argv[2]
    allow = {tuple(a.split(":", 1)) for i, a in enumerate(sys.argv) if i > 3 and sys.argv[i - 1] == "--allow"}
    rows, diffs, compared, status, refused = [], [], 0, 0, 0
    for job in JOBS:
        base, new = load(base_dir, job), load(new_dir, job)
        if base is None or new is None:
            print(f"FAIL: {job}: missing in {'baseline' if base is None else 'new run'}")
            status = 1
            continue
        nf = {(f["root"], f["path"]): f for f in new["files"]}
        for root in sorted(base["roots"]):
            if root not in new["roots"]:
                print(f"FAIL: {job}: root {root} is not in the new run")
                status = 1
                continue
            files = [f for f in base["files"] if f["root"] == root]
            same = missing = 0
            for f in files:
                g = nf.get((f["root"], f["path"]))
                if g is None:
                    missing += 1
                    refused += 1
                    diffs.append(f"{job} {root}:{f['path']}: not in the new run")
                    continue
                changed = sorted(k for k in f if f[k] != g.get(k))
                if changed:
                    ok = all((root, k) in allow for k in changed)
                    refused += not ok
                    diffs.append(f"{job} {root}:{f['path']}: differs in {', '.join(changed)}{' (allowed)' if ok else ''}")
                    for k in changed:
                        if k != "defined":
                            diffs.append(f"    {k}: {json.dumps(f[k], sort_keys=True)[:300]} -> {json.dumps(g.get(k), sort_keys=True)[:300]}")
                        else:
                            a, b = set(f[k]), set(g.get(k) or [])
                            diffs.append(f"    defined: {len(a)} -> {len(b)}, lost {len(a - b)}, gained {len(b - a)}")
                else:
                    same += 1
            compared += len(files)
            added = sum(1 for k in nf if k[0] == root) - (len(files) - missing)
            b, n = base["roots"][root], new["roots"][root]
            rows.append((job, root, len(files), same, missing, added,
                         json.dumps(b["read"], sort_keys=True), json.dumps(n["read"], sort_keys=True)))
        new_roots = sorted(set(new["roots"]) - set(base["roots"]))
        rows.append((job, f"({len(new_roots)} new roots)", "", "", "", sum(1 for k in nf if k[0] in new_roots), "", ""))
    print("| job | root | baseline files | identical | missing | added in new run | read, baseline | read, new |")
    print("|---|---|---|---|---|---|---|---|")
    for r in rows:
        print("| " + " | ".join(str(c) for c in r) + " |")
    print()
    print(f"baseline files compared: {compared}; differences: {len(diffs)} lines")
    for d in diffs:
        print(d)
    if compared == 0:
        print("FAIL: nothing was compared")
        status = 1
    print(f"files that differ and are not allowed, or are missing: {refused}")
    if refused:
        status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
