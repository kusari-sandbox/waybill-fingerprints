# Evidence and probes for `cpe/`

`cpe/` holds the CPE pairs waybill gives `pkg:generic` components (waybill
spec 1967). The 84 entries (99 pairs, 96 distinct) were waybill's own table
until then, and were moved here unchanged.

## Where the data came from

- **Source:** `waybill-cli/src/generate/cpe_table.toml` in
  kusari-oss/waybill at `f7772d3b0a07cd27be627c880aaefc86200549ad`.
- **Conversion:** waybill's
  `specs/1967-cpe-identity-corpus/measurements/toml_to_cpe.py` at
  `d16592e8f8bf8f43093957f7a51bedd897521cb9`, run with
  `--evidence-prefix measurements/cpe` under Python 3.12. It copies every
  field of every pair and rewrites only the two evidence paths. It printed
  `rows 84, pairs 99, evidence files 9`.
- **Check:** `diff -r` of its output against the copy in waybill's branch
  (`waybill-cli/src/scan_fs/binary/identity/snapshot/cpe/` at `d16592e8`)
  shows no difference.

## The evidence files

Each is copied byte for byte from waybill at `f7772d3b`; the directory is
the waybill spec directory it came from.

| File here | Path in waybill | What it holds |
|---|---|---|
| `1283-nix-allow-ifd/nvd-titles.txt` | `specs/1283-nix-allow-ifd/measurements/cpe/nvd-titles.txt` | title queries |
| `1375-generic-cpe-table/nvd-titles-2026-11-12.txt` | `specs/1375-generic-cpe-table/measurements/nvd-titles-2026-11-12.txt` | title queries |
| `1375-generic-cpe-table/nvd-titles-existing.txt` | `specs/1375-generic-cpe-table/measurements/nvd-titles-existing.txt` | title queries |
| `1375-generic-cpe-table/nvd-titles.txt` | `specs/1375-generic-cpe-table/measurements/nvd-titles.txt` | title queries |
| `1375-generic-cpe-table/nvd-vendor-cves-2026-11-13.tsv` | `specs/1375-generic-cpe-table/measurements/nvd-vendor-cves-2026-11-13.tsv` | dictionary counts per vendor |
| `1395-nix-python-cpe/nvd-titles.txt` | `specs/1395-nix-python-cpe/measurements/nvd-titles.txt` | title queries |
| `1644-bare-version-anchors/nvd-titles-2026-11-22.txt` | `specs/1644-bare-version-anchors/measurements/nvd-titles-2026-11-22.txt` | title queries |
| `1644-bare-version-anchors/nvd-vendor-cves-2026-11-22.tsv` | `specs/1644-bare-version-anchors/measurements/nvd-vendor-cves-2026-11-22.tsv` | dictionary counts per vendor |
| `nix-curated-cpe-gaps/nvd-titles.txt` | `specs/nix-curated-cpe-gaps/measurements/nvd-titles.txt` | title queries |

- **The two `.tsv` files also have a `cves` column:** how many records NVD
  files under each vendor. It is why a row with several vendors lists one
  first. Nothing reads it here, and `cpe/` itself carries no such count.
- **The probe that wrote the `.tsv` files** (`nvd-vendor-cves.py`) stays in
  waybill beside the originals: it reads waybill's source, not `cpe/`.

## The pairs re-probed here, 2026-12-16

`scripts/probe-cpe-dictionary.sh`, run from this repository with no
arguments and no API key, over the 96 distinct pairs:

- **`probe-2026-12-16.tsv`:** 95 pairs returned a count above 0. One
  request, `gnu:ed`, timed out and is recorded as `ERR`, so the run exited 1.
- **`probe-2026-12-16-retry.tsv`:** `gnu:ed` alone, which returned 3.
- **Controls, both runs:** `openssl:openssl` 387; the fixture pair 0.
- **Against the recorded counts:** 90 pairs have the same count as
  `dictionary_entries`. Six have more entries now, none fewer: `gnu:glibc`
  196 to 201, `gnu:gnutls` 366 to 370, `perl:perl` 614 to 626,
  `python:python` 651 to 670, `sqlite:sqlite` 372 to 376,
  `tatsuhiro-t:ngtcp2` 54 to 58.

`cpe/` keeps the counts and dates of the observations it cites; this run
shows the probe works from here and that every pair is still in the
dictionary.

## Probes kept here

- **`scripts/probe-cpe-dictionary.sh`**: asks NVD's dictionary for the
  entry count of each pair in `cpe/`, or of the pairs given, with a
  positive and a negative control.
- **`cpe-titles.py`**: the title query. Its output is what the
  `nvd-titles*.txt` files hold.
- **`mutations.py`**: breaks the data one rule at a time and requires
  `scripts/check_cpe.py` to fail. Its output is `mutations.md`; CI re-runs
  it and compares.

## Names without an entry

`rejected.json` lists the names that are in NVD's dictionary as other
software, with waybill's reason for each. `scripts/check_cpe.py` refuses an
entry for any of them.
