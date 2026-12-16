"""Per-build symbol lists, from census-1963's documents (issue #5).

Usage (from the repository root):
    python3 -I -B measurements/own-sets/extract.py \
        --job linux=<run id>=<artifact dir> --job macos=... --job windows=...

Each <artifact dir> is one job's artifact as `gh run download` writes it
(`census-1963-linux/` and so on) from the `census-1963` workflow of
kusari-sandbox/waybill-fixture-therock-sdk. Nothing is read from a binary
here: the census read them with readelf, nm and llvm-readobj.

Writes:
- `observations/symbols/<sha256>.txt`: the symbols one file defines, sorted,
  one per line: ELF `.dynsym` plus `.symtab` global and weak definitions,
  Mach-O external symbols without the leading underscore, PE named exports;
- `observations/index.json`: for each list, the file's SHA-256, where the
  census saw it, and what it is.

What a file is never comes from the symbols under test:
- `package`: the package that owns it, from the package manager's database;
- `keg`: its Homebrew keg;
- `banner`: on Windows, where no package database owns the files, the
  version banner in the file itself;
- `tag`: the upstream tag a control was built from;
- `sibling`: a Windows `libssl` with no banner of its own takes the banner
  of the `libcrypto` in the same directory. These are tested, never learned
  from.

A file is a `build` of an entry's library file when it is a shared library
named for it and its version is one the sets are learned from (`LEARN_FROM`);
everything else kept is a `sample`: library files of earlier versions, tools, engines, statically
linked programs, and builds that vendor a library (of those, only the file
that links the library in). TheRock's files are left out: their packages are
not in any package database.
"""

import argparse
import collections
import json
import pathlib
import re
import sys

OUT = pathlib.Path("observations")

# Package or keg name -> entry slug. The names are the distributions' own.
PACKAGE_ENTRY = [
    (r"^(libssl|libcrypto)(1\.0\.0|1\.0\.2|1\.1|3|3t64)?$|^openssl(@[0-9.]+)?$|^openssl-provider-legacy$", "openssl"),
    (r"^libressl([0-9.]+-lib(crypto|ssl|tls))?$", "libressl"),
    (r"^android-libboringssl$|^boringssl$", "boringssl"),
    (r"^(zlib|zlib1g)$", "zlib"),
    (r"^(sqlite|libsqlite3-0)$", "sqlite"),
    (r"^(pcre2|libpcre2-8-0)$", "pcre2"),
    (r"^(pcre|libpcre3)$", "pcre"),
    (r"^(gnutls|libgnutls30|libgnutls30t64)$", "gnutls"),
    (r"^(curl|libcurl4|libcurl4t64|libcurl3-gnutls|libcurl3t64-gnutls)$", "curl"),
    (r"^(expat|libexpat1)$", "expat"),
    (r"^(xz|liblzma5)$", "liblzma"),
    (r"^(zstd|libzstd1)$", "zstd"),
    (r"^(ncurses|libncursesw6|libncurses6)$", "ncurses"),
    (r"^(gmp|libgmp10)$", "gmp"),
    (r"^libblkid1$", "libblkid"),
    (r"^libcap2$", "libcap"),
    (r"^libdrm2$", "libdrm"),
    (r"^libdw1(t64)?$", "libdw"),
    (r"^libelf1(t64)?$", "libelf"),
    (r"^libmount1$", "libmount"),
    (r"^libnl-3-200$", "libnl"),
    (r"^(mpfr|libmpfr6)$", "mpfr"),
    (r"^libnuma1$", "numactl"),
]
FORKS = ("openssl", "libressl", "boringssl")
# A fork's library files. Its packages also ship engines and providers, some
# named like libraries (OpenSSL 1.0.2's `libgost.so`, `libgmp.so`): those are
# samples, not builds.
FORK_FILES = {"openssl": {"libcrypto", "libssl"}, "libressl": {"libcrypto", "libssl", "libtls"},
              "boringssl": {"libcrypto", "libssl"}}
# What a vendoring build is known to carry, from the vendor's own sources.
# The earliest version an entry's sets are learned from. Earlier builds are
# tested, not learned from: OpenSSL before 1.1.1 lacks most of what later
# releases alone define, and learning from it leaves 46 of 534 `libcrypto`
# symbols (measurements/own-sets/README.md).
LEARN_FROM = {"openssl": (1, 1, 1)}
VENDORS = {"grpcio": "boringssl", "electron": "boringssl"}
# The one file of each vendoring build that links the library in.
VENDOR_FILE = re.compile(r"^(cygrpc\..*|electron|electron\.exe|Electron Framework)$")
BANNERS = [
    ("libressl", "LibreSSL ", re.compile(r"^LibreSSL (\d+\.\d+\.\d+)")),
    ("openssl", "OpenSSL ", re.compile(r"^OpenSSL (\d+\.\d+\.\d+[a-z]*)")),
]
LIB = re.compile(r"^(?:lib|msys-)([A-Za-z_+][A-Za-z0-9_+]*?(?:-gnutls)?)(?:[-.][0-9].*|_+)?\.(?:so|dylib|dll)(?:[.0-9]*)$", re.I)
SKIP_ROOTS = {"sdk"}


def entry_of(package):
    for pat, slug in PACKAGE_ENTRY:
        if re.search(pat, package):
            return slug
    return None


def upstream(version, how):
    v = version.split(":", 1)[-1]
    if how == "keg":
        return re.sub(r"_\d+$", "", v)
    v = re.sub(r"-r\d+$", "", v)
    return v.rsplit("-", 1)[0] if "-" in v else v


def version_key(version):
    return tuple(int(m) for m in re.findall(r"\d+", version)[:3])


def lib_file(path):
    m = LIB.match(path.rsplit("/", 1)[-1])
    return "lib" + m.group(1).lower() if m else None


def banner_of(f):
    for slug, term, pat in BANNERS:
        for text in ((f.get("strings") or {}).get(term) or {}).get("versioned", []):
            m = pat.match(text)
            if m:
                return slug, m.group(1)
    return None


def classify(f, siblings):
    """(entry, version, identity, package text) or None when nothing says what it is."""
    o = f.get("owner")
    if o:
        vendor = VENDORS.get(o["package"])
        if vendor:
            if not VENDOR_FILE.match(f["path"].rsplit("/", 1)[-1]):
                return None
            return vendor, None, "vendor", f"{o['package']} {o['version']}"
        slug = entry_of(o["package"])
        if slug:
            how = "keg" if o["from"] == "keg" else ("tag" if o["package"] == "boringssl" else "package")
            v = o["version"] if how == "tag" else upstream(o["version"], how)
            return slug, v, how, f"{f['root']} {o['package']} {o['version']}"
        return None
    b = banner_of(f)
    if b:
        return b[0], b[1], "banner", f"{f['root']} {f['path']}"
    s = siblings.get((f["root"], f["path"].rsplit("/", 1)[0] if "/" in f["path"] else ""))
    if s and lib_file(f["path"]) in ("libssl", "libtls"):
        return s[0], s[1], "sibling", f"{f['root']} {f['path']}"
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--job", action="append", required=True, help="<job>=<run id>=<artifact dir>")
    a = ap.parse_args()

    seen = {}
    counts = collections.Counter()
    for spec in a.job:
        job, run, d = spec.split("=", 2)
        doc = json.loads((pathlib.Path(d) / f"{job}.json").read_text())
        files = [f for f in doc["files"] if f.get("candidate") and f["root"] not in SKIP_ROOTS]
        siblings = {}
        for f in files:
            if not f.get("owner") and lib_file(f["path"]) == "libcrypto" and banner_of(f):
                siblings[(f["root"], f["path"].rsplit("/", 1)[0] if "/" in f["path"] else "")] = banner_of(f)
        for f in files:
            k = classify(f, siblings)
            if not k:
                counts["kept by the census, identity unknown"] += 1
                continue
            entry, version, identity, package = k
            symbols = sorted(set(f.get("defined") or []) | set(f.get("tab_only") or []))
            lf = lib_file(f["path"])
            shared = bool(f.get("soname")) or f["format"] == "pe"
            build = (bool(symbols) and shared and lf is not None and identity in ("package", "keg", "banner", "tag")
                     and lf in FORK_FILES.get(entry, {lf})
                     and version_key(version) >= LEARN_FROM.get(entry, ()))
            rec = {
                "sha256": f["sha256"], "format": f["format"], "entry": entry,
                "role": "build" if build else "sample",
                "file": lf if build or (shared and lf in FORK_FILES.get(entry, ())) else None,
                "version": version, "identity": identity, "package": package,
                "symbols": len(symbols),
                "tables": {"dynsym": f["dyn_defined"], "symtab": f["tab_defined"]} if f["format"] == "elf" else None,
                "tool": doc["tools"][f["format"]]["version"],
                "seen": [{"run": run, "job": job, "root": f["root"], "path": f["path"]}],
            }
            old = seen.get(f["sha256"])
            if old:
                same = ("entry", "format", "symbols")
                if any(old[0][k] != rec[k] for k in same) or old[1] != symbols:
                    print(f"FAIL: {f['sha256']} read differently at {old[0]['seen'][0]} and {rec['seen'][0]}", file=sys.stderr)
                    return 1
                # A build outranks a sample, and a package a copy of its file.
                if old[0]["role"] == "sample" and rec["role"] == "build":
                    rec["seen"] = old[0]["seen"] + rec["seen"]
                    seen[f["sha256"]] = (rec, symbols)
                else:
                    old[0]["seen"] += rec["seen"]
                continue
            seen[f["sha256"]] = (rec, symbols)

    if not seen:
        print("FAIL: no file was kept", file=sys.stderr)
        return 1
    (OUT / "symbols").mkdir(parents=True, exist_ok=True)
    for old in (OUT / "symbols").glob("*.txt"):
        old.unlink()
    index, size = [], 0
    for sha, (rec, symbols) in sorted(seen.items()):
        rec["seen"].sort(key=lambda s: (s["job"], s["root"], s["path"]))
        if symbols:
            text = "\n".join(symbols) + "\n"
            (OUT / "symbols" / f"{sha}.txt").write_bytes(text.encode())
            size += len(text.encode())
        index.append(rec)
        counts[f"{rec['role']}, {'with symbols' if symbols else 'no symbols'}"] += 1
    index.sort(key=lambda r: (r["entry"], r["role"], r["file"] or "", r["version"] or "", r["sha256"]))
    (OUT / "index.json").write_text(json.dumps({"schema": "observations/v1", "files": index}, indent=1, sort_keys=True) + "\n")
    for k, v in sorted(counts.items()):
        print(f"{v:5}  {k}")
    print(f"{size:9} bytes of symbol lists in {sum(1 for r in index if r['symbols'])} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
