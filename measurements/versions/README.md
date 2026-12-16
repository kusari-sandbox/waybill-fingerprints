# OpenSSL release series from symbols: what was measured

The `versions` field of `symbols/openssl.json` (waybill spec 1963, design
note section 5), and whether it places files of known version. Every number
comes from a file here or under `observations/`, named beside it.

## The data

- **Ledgers:** OpenSSL's `util/libcrypto.num` at the last release of each of
  ten series, fetched by `fetch_ledgers.py` at the tag's commit and kept
  byte for byte in `observations/ledgers/openssl/` (3.8 MB). `index.json`
  there gives each tag, commit and SHA-256.
- **The tags** are the last release of each series as OpenSSL's repository
  listed them on 2026-12-15: `OpenSSL_1_1_1w`, `openssl-3.0.22`, `-3.1.8`,
  `-3.2.6`, `-3.3.7`, `-3.4.8`, `-3.5.10`, `-3.6.5`, `-4.0.4`, `-4.1.1`.
- **`versions`** is derived by `scripts/derive_versions.py`: a series' set
  is every name whose ledger status begins `EXIST`, stored as what it adds
  to and removes from the series before.

| Series | 1.1 | 3.0 | 3.1 | 3.2 | 3.3 | 3.4 | 3.5 | 3.6 | 4.0 | 4.1 |
|---|---|---|---|---|---|---|---|---|---|---|
| added | 4,442 | 1,051 | 6 | 101 | 12 | 186 | 190 | 23 | 33 | 18 |
| removed | 0 | 70 | 0 | 0 | 0 | 0 | 0 | 0 | 257 | 0 |

## Known answers

| Check | Result |
|---|---|
| The ledgers are the ones waybill's spec 1963 read (`ledgers.json` `sources` at waybill commit `03e7381`) | 10 of 10 SHA-256s equal. |
| The derived series equal spec 1963's (`ledgers.json` `openssl_minor_deltas.libcrypto`) | 10 of 10 series, name for name. |
| The tool notices a stale field | Before `--write`, the check failed with `versions differs from what the ledgers give`. |

The first two were compared once against waybill's file and are not re-run
in CI; CI re-derives `versions` from the committed ledgers and checks each
ledger's SHA-256.

## Placement

`placement.py` writes `placement.md` and `placement.json`; CI re-runs it and
fails if either changes. The rule: a series is consistent with a file when
the file defines no symbol the series lacks, among symbols any series knows,
and at least one symbol the series added.

- **OpenSSL `libcrypto` builds:** 15 of 15 are consistent with exactly their
  true series. They are 12 versions, 1.1.1n to 4.1.1, in ELF, Mach-O and PE.
- **Series with a build tested:** 1.1, 3.0, 3.1, 3.3, 3.5, 3.6, 4.1.
  **Not tested:** 3.2, 3.4 and 4.0, of which the census has no build.
- **Statically linked OpenSSL programs:** 2 of 2 placed in 3.5, from 4,523
  and 4,808 ledger symbols in `.symtab`.
- **OpenSSL library files older than 1.1.1** (tested, not learned from):
  1.1.0l is placed in 1.1. Both 1.0.2 builds are also given 1.1, which is
  wrong: there is no 1.0 series for them to be consistent with instead.
- **Other forks' `libcrypto` builds:** the rule gives none of the 17 any
  series. `versions` is consulted only for a file already identified as
  OpenSSL; this shows it does not mislabel one that is not.

## Why there is no 1.0 series

A 1.0 series was tried, from `util/libeay.num` at `OpenSSL_1_0_2u` (commit
`e818b74b`, SHA-256 `c6acf609…4ec4`); the placement it gave is kept in
`placement_with_1.0_ledger.md`.

- **It fixed 2 files and broke 5.** Both 1.0.2 builds moved to 1.0. But 3
  of the 15 builds (Homebrew's two dylibs and MSYS2's DLL) and both static
  programs became consistent with no series.
- **Why:** those five expose symbols that are not part of the exported API.
  Some carry names 1.0 exported and later releases kept internally. Once a
  ledger knows such a name, the file "defines a symbol its series lacks".
- **What it costs to leave out:** as measured, nothing identifies a 1.0.2
  build as OpenSSL by symbols (it defines 46 of the 534), so the rule is not
  reached for one.

## Limits

- **A series, not a release.** The sets tell 3.5 from 3.6, not 3.5.9 from
  3.5.10.
- **`libcrypto` only,** as spec 1963 measured. `libssl` is not derived.
- **Three series are untested** on a real build (above).
- **A new series needs a new ledger.** Until it is added, a build of it is
  consistent with no series.
