"""Break `cpe/` one rule at a time and watch `scripts/check_cpe.py` fail.

Usage (from the repository root):
    python3 -I -B measurements/cpe/mutations.py

Each mutation is applied to a copy of `cpe/`, its evidence, `libraries/` and
`symbols/` in a temporary directory. The checker must exit 1 and name the
fault; on the unchanged copy it must exit 0. Writes `mutations.md` beside
this file and fails when any mutation is missed, so a check that stopped
checking does not look like a check that passed.
"""

import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

HERE = pathlib.Path(__file__).parent
CHECK = pathlib.Path("scripts/check_cpe.py").resolve()


def edit(root, rel, fn):
    p = root / rel
    j = json.loads(p.read_text())
    fn(j)
    p.write_text(json.dumps(j, indent=2) + "\n")


def pair0(slug, fn):
    return lambda root: edit(root, f"cpe/{slug}.json", lambda j: fn(j["pairs"][0]))


def index(fn):
    return lambda root: edit(root, "cpe/index.json", lambda j: fn(j["entries"]))


def add_entry(slug):
    def go(root):
        j = json.loads((root / "cpe/bash.json").read_text())
        j["slug"] = slug
        (root / f"cpe/{slug}.json").write_text(json.dumps(j, indent=2) + "\n")
        edit(root, "cpe/index.json", lambda i: (i["entries"].append({"slug": slug, "path": f"{slug}.json"}),
                                                i["entries"].sort(key=lambda e: e["slug"])))
    return go


def drop_title(root):
    p = root / "measurements/cpe/1375-generic-cpe-table/nvd-titles.txt"
    text = p.read_text()
    assert "=== bash (" in text
    p.write_text(text.replace("=== bash (", "=== bash-removed ("))


MUTATIONS = [
    ("nothing changed", lambda root: None, None),
    ("index entries out of order", index(lambda e: e.reverse()), "not sorted by slug"),
    ("a slug listed twice", index(lambda e: e.insert(0, dict(e[0]))), "is listed 2 times"),
    ("a file the index does not list", index(lambda e: e.pop(0)), "is not in index.json"),
    ("a listed file missing", lambda root: (root / "cpe/zlib.json").unlink(), "which has no file"),
    ("a file holding another slug", lambda root: edit(root, "cpe/zlib.json", lambda j: j.update(slug="bash")), "slug is bash"),
    ("an unknown field in a pair", pair0("bash", lambda p: p.update(note="x")), "pair fields"),
    ("a pair without its title evidence", pair0("bash", lambda p: p.pop("title_evidence")), "pair fields"),
    ("an entry with no pairs", lambda root: edit(root, "cpe/bash.json", lambda j: j.update(pairs=[])), "no pairs"),
    ("a pair listed twice in an entry", lambda root: edit(root, "cpe/bash.json", lambda j: j["pairs"].append(dict(j["pairs"][0]))), "is listed twice"),
    ("a vendor that is not a CPE component", pair0("bash", lambda p: p.update(vendor="GNU Project")), "does not form a CPE 2.3 name"),
    ("a pair NVD's dictionary lacks (0 entries)", pair0("bash", lambda p: p.update(dictionary_entries=0)), "can only ever match nothing"),
    ("a count that differs from its evidence", pair0("bash", lambda p: p.update(dictionary_entries=p["dictionary_entries"] + 1)), "dictionary entries, but"),
    ("an observation date that is not a date", pair0("bash", lambda p: p.update(observed="2026-13-01")), "not a YYYY-MM-DD date"),
    ("an evidence file that is not committed", pair0("bash", lambda p: p.update(title_evidence="measurements/cpe/none.txt")), "is not a committed file"),
    ("a shared pair recorded two ways", pair0("python3-minimal", lambda p: p.update(observed="2026-01-01")), "is recorded differently"),
    ("a product with no title query", drop_title, "title query"),
    ("a measured vendor replaced by the name", pair0("expat", lambda p: p.update(vendor="expat")), "is the component name"),
    ("a vulnerability field", pair0("bash", lambda p: p.update(cves=18)), "holds a vulnerability field"),
    ("an advisory identifier", pair0("bash", lambda p: p.update(title_evidence="measurements/cpe/CVE-2026-1.txt")), "holds an advisory identifier"),
    ("an entry for a rejected name", add_entry("ninja"), "ninja is a rejected name"),
    ("a library named for another's slug", lambda root: edit(root, "libraries/curl.json", lambda j: j["names"].append("zlib")), "zlib is a name of curl"),
    ("a library named for a cpe/ slug", lambda root: edit(root, "libraries/curl.json", lambda j: j["names"].append("bash")), "bash is a name of curl"),
]


def main():
    rows, missed = [], 0
    for what, mutate, want in MUTATIONS:
        with tempfile.TemporaryDirectory() as d:
            root = pathlib.Path(d)
            for sub in ("cpe", "measurements/cpe", "libraries", "symbols"):
                shutil.copytree(sub, root / sub)
            mutate(root)
            r = subprocess.run([sys.executable, "-I", "-B", str(CHECK), "--root", d], capture_output=True, text=True)
        if want is None:
            ok = r.returncode == 0
            rows.append((what, "passes", "yes" if ok else f"NO: exit {r.returncode}"))
        else:
            ok = r.returncode == 1 and want in r.stderr
            rows.append((what, f"fails: `{want}`", "yes" if ok else f"NO: exit {r.returncode}"))
        missed += not ok
    out = ["# What `scripts/check_cpe.py` catches", "",
           "Written by `mutations.py`: each fault is made in a copy of the data, and the checker must fail and name it.", "",
           "| Fault | Expected | Seen |", "|---|---|---|"]
    out += [f"| {a} | {b} | {c} |" for a, b, c in rows]
    out += ["", f"{len(rows) - 1} faults, {len(rows) - 1 - missed + (rows[0][2] != 'yes')} caught; the unchanged data {'passes' if rows[0][2] == 'yes' else 'FAILS'}.", ""]
    (HERE / "mutations.md").write_text("\n".join(out))
    print(out[-2])
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
