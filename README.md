# mikebom-fingerprints

Symbol-fingerprint corpus consumed by [mikebom](https://github.com/kusari-sandbox/mikebom).

Each entry in `corpus/<library>.json` describes how to identify a
statically-linked C library from the public-API symbols it exports
in a binary's `.dynsym` table. mikebom-cli loads SHA-pinned snapshots
of this repo at scan time and emits `pkg:generic/<library>` (or the
record's declared PURL) for each library it identifies.

## What this corpus IS

- A versioned, SHA-pinned collection of symbol-fingerprint records.
- Independently growable: new libraries are added here without
  touching mikebom-cli.
- Apache-2.0 licensed; PRs welcome.

## What this corpus is NOT

- A vulnerability database. The corpus identifies libraries; CVE
  matching is downstream.
- A general "binary analysis" data source. CPE candidates, embedded
  version strings, and other binary metadata stay inside mikebom-cli.
- A registry. Records are append-only via PR review; there's no API
  for runtime mutation.

## Repo layout

```text
.
├── README.md                                # This file
├── CONTRIBUTING.md                          # PR template + reviewer guidelines
├── LICENSE                                  # Apache-2.0
├── corpus/
│   ├── index.json                           # Aggregated index enumerating per-library files
│   ├── openssl.json                         # One record per library file
│   ├── zlib.json
│   ├── libcurl.json
│   ├── sqlite.json
│   ├── pcre.json
│   ├── pcre2.json
│   └── gnutls.json
├── schema/
│   ├── fingerprint-record.v1.json           # JSON Schema for `corpus/<library>.json`
│   └── index.v1.json                        # JSON Schema for `corpus/index.json`
├── scripts/
│   ├── validate.sh                          # Local pre-flight validator (matches CI)
│   └── validate-invariants.sh               # Cross-field invariant checker
└── .github/workflows/
    └── validate-corpus.yml                  # CI: schema + invariants validation
```

## How mikebom consumes this corpus

1. mikebom-cli is built with a corpus-SHA pin in its `Cargo.toml` (`[package.metadata.fingerprints].corpus_sha`).
2. Operators opt in with `mikebom sbom scan --fingerprints-corpus`.
3. mikebom-cli pulls the SHA-pinned snapshot from `https://github.com/kusari-sandbox/mikebom-fingerprints/archive/<sha>.tar.gz`, caches it at `~/.cache/mikebom/fingerprints/<sha>/`, and stamps `mikebom:fingerprint-corpus-sha: <12-hex>` on every match for provenance.

See [mikebom milestone 108 spec](https://github.com/kusari-sandbox/mikebom/blob/main/specs/108-fingerprint-corpus/spec.md) for the full design.

## How to add a library

See [`CONTRIBUTING.md`](./CONTRIBUTING.md) for the step-by-step. Short version:

1. Fork this repo.
2. Add `corpus/<library>.json` conforming to `schema/fingerprint-record.v1.json`.
3. Update `corpus/index.json` to enumerate the new file.
4. Run `scripts/validate.sh` locally.
5. Open a PR. CI runs schema validation + the cross-field invariants in `scripts/validate-invariants.sh`.
6. On merge, the new corpus SHA is consumed by the next mikebom-cli release that bumps the pin.

## License

Apache-2.0 — see [`LICENSE`](./LICENSE).
