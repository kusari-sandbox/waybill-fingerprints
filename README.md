# waybill-fingerprints

Identity data consumed by [waybill](https://github.com/kusari-oss/waybill):
the facts waybill identifies libraries in binaries by. Two kinds live here:

- **`libraries/`**: the identity corpus. One entry per library: its
  names, the version banner it embeds in a binary (a prefix and a version
  grammar) or the anchor that makes a bare version string meaningful, and
  the evidence for both. waybill embeds a pinned snapshot of this
  directory in each release; `waybill corpus update` takes a newer commit
  on request. See waybill's
  [identity corpus reference](https://github.com/kusari-oss/waybill/blob/main/docs/reference/identity-corpus.md).
- **`corpus/`**: symbol-fingerprint records, read with
  `waybill sbom scan --fingerprints-corpus` (milestone 108). Each
  `corpus/<library>.json` identifies a statically linked C library from
  the public-API symbols it exports.

A third kind is being prepared and is read by no waybill release yet:

- **`symbols/`**: own symbol sets (waybill spec 1963). For each library
  file, the symbols every observed build of the library defines and no
  build of another library does. Each set is regenerated from the builds it
  lists, whose symbol lists are in `observations/`, by
  `scripts/derive_symbols.py`. How well the sets separate libraries is
  measured in [`measurements/own-sets/`](./measurements/own-sets/README.md).

## What this repository IS

- A versioned, commit-pinned collection of identity data. Every SBOM
  waybill writes names the commit of `libraries/` it used, so a scan can
  be reproduced with `waybill sbom scan --corpus-rev <commit>`.
- Independently growable: a library whose version fits an existing
  grammar is added here without touching waybill.
- Data, never code. An entry chooses among the grammars waybill's engine
  implements; it cannot add behaviour.
- Apache-2.0 licensed; PRs welcome.

## What this repository is NOT

- A vulnerability database. The data identifies libraries; CVE matching
  is downstream.
- A registry. Entries change by reviewed PR; there's no API for runtime
  mutation.

## Repo layout

```text
.
├── README.md
├── CONTRIBUTING.md
├── LICENSE                                  # Apache-2.0
├── libraries/
│   ├── index.json                           # Lists the entry files (format version 1)
│   ├── zlib.json                            # One entry per library
│   └── …
├── corpus/
│   ├── index.json                           # Lists the fingerprint records
│   ├── openssl.json                         # One record per library
│   └── …
├── symbols/
│   ├── openssl.json                         # One file per entry: its own symbol sets
│   └── …
├── observations/
│   ├── index.json                           # Each observed file: digest, source, identity
│   └── symbols/<sha256>.txt                 # The symbols one binary defines
├── measurements/
│   └── own-sets/                            # Probes and their outputs for symbols/
├── schema/
│   ├── library-entry.v1.json                # JSON Schema for `libraries/<slug>.json`
│   ├── library-index.v1.json                # JSON Schema for `libraries/index.json`
│   ├── fingerprint-record.v1.json           # JSON Schema for `corpus/<library>.json`
│   ├── index.v1.json                        # JSON Schema for `corpus/index.json`
│   └── symbol-sets.v1.json                  # JSON Schema for `symbols/<slug>.json`
├── scripts/
│   ├── validate.sh                          # Local pre-flight validator (matches CI)
│   ├── derive_symbols.py                    # Regenerates and checks `symbols/`
│   └── validate-invariants.sh               # Cross-field invariant checker
└── .github/workflows/
    └── validate-corpus.yml                  # CI: schema + invariants validation
```

## Adding or changing a library entry

1. Add `libraries/<slug>.json` conforming to `schema/library-entry.v1.json`,
   and list it in `libraries/index.json`.
2. Give it **samples** taken from real builds (`{text, version}`: each text
   must identify this library at that version, and no other), the builds
   the banner was **observed** in, its **provenance**, and a source in
   `evidence.alias_sources` for every name beyond the slug.
3. Run `scripts/validate.sh`. CI runs the schemas and the cross-field
   invariants: unique slugs, the index equal to the files present, and no
   banner prefix that equals or begins another.
4. To try it before it merges: `waybill sbom scan --corpus-source
   <checkout>/libraries`. waybill checks every sample through its engine
   and refuses the source if one fails.

A library whose version needs a new grammar needs a waybill change and a
schema change together.

## Adding a fingerprint record

See [`CONTRIBUTING.md`](./CONTRIBUTING.md). Add `corpus/<library>.json`
conforming to `schema/fingerprint-record.v1.json`, list it in
`corpus/index.json`, and run `scripts/validate.sh`.

## License

Apache-2.0 — see [`LICENSE`](./LICENSE).
