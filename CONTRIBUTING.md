# Contributing to waybill-fingerprints

Thank you for considering a contribution. This corpus's strength is
its breadth — every library you add lets waybill identify one more
piece of the static-link supply chain.

## Adding a new library

### Step 1 — Decide if this library belongs here

The fingerprint approach works when:

- The library exports a stable set of public-API symbols that don't
  vary across minor versions.
- At least ~15 of those symbols carry a library-distinctive prefix
  (`SSL_`, `sqlite3_`, `curl_easy_`) or otherwise unique naming.
- The library is meaningfully present in real-world binaries via
  static linking (look at `ldd` output: dynamically-linked-only
  libraries are already identified via the existing dynamic-linkage
  reader in waybill).

The fingerprint approach does NOT work well when:

- The record lists symbols a fork also defines. OpenSSL, LibreSSL and
  BoringSSL share most of their API, so a hand-picked list of common
  functions matches all three. Each fork's *own* symbols do tell them
  apart; see "Own symbol sets" below.
- The public API is huge with no stable 10-symbol slice (LLVM is
  a canonical example — too many entry points across too many
  sub-libraries).
- The binary in question links the library via dlopen() + per-version
  symbol lookups (the symbols may not appear in `.dynsym` at all).

If you're not sure, open an issue first; we can triage together.

### Step 2 — Write the record

Create `corpus/<library>.json` matching `schema/fingerprint-record.v1.json`:

```json
{
  "library": "libxml2",
  "target_purl": "pkg:generic/libxml2",
  "symbols": [
    "xmlParseDoc",
    "xmlReaderNewMemory",
    "xmlFreeDoc",
    "xmlNewDoc",
    "xmlSaveFormatFileEnc",
    "xmlXPathEvalExpression",
    "xmlXPathFreeContext",
    "xmlInitParser",
    "xmlCleanupParser",
    "xmlNodeGetContent",
    "xmlGetProp",
    "xmlHasProp",
    "xmlAddChild",
    "xmlNewNode"
  ],
  "min_symbols": 10,
  "version_hint": ">=2.9",
  "notes": "Public API stable across libxml2 2.9.x and 2.10.x. min_symbols=10 because 8 of these (xml* prefix) can also appear in libxslt-using binaries that statically embed libxml2 fragments; 10+ is the practical floor for confident identification."
}
```

### Step 3 — Picking `min_symbols`

This is the most important field. Wrong value = false positives.

Rule of thumb:

- **5-7**: tightly-versioned library with unmistakable symbols. SQLite (`sqlite3_*` prefix) is the canonical case — the prefix alone disambiguates.
- **8-10**: typical case. Library has a distinctive prefix but some symbols overlap with related libraries.
- **11-15**: promiscuous library whose individual symbols appear in many binaries that aren't the library itself. zlib's `inflate`/`deflate` show up in any binary that statically embeds a compression helper.
- **>15**: rare; usually means the library is too noisy to fingerprint reliably.

The CI enforces `min_symbols >= 5` and `symbols.length >= min_symbols` (the mathematical floor — can't match more than the record lists). Higher `min_symbols` reduces false positives but also reduces true positives (a stripped binary may not export all symbols). The existing seeded records use an 80% match floor (8 of 10) inherited from milestone 099 — a reasonable default to start from when authoring a new record.

Document your choice in `notes:` so a future maintainer can audit.

### Step 4 — Pick symbols carefully

- **DO** include symbols with the library's distinctive prefix (`SSL_`, `curl_easy_`, `gnutls_`).
- **DO** include symbols that are part of the library's documented public API. Internal helpers may not be exported in stripped builds.
- **DON'T** include common-prefix tripwire terms: `init`, `start`, `open`, `close`, `read`, `write`, `error`, `version`, `info`, `debug`. CI rejects these unless you justify in `notes:` with `# tripwire-ok: <reason>`.
- **DON'T** include version-specific symbols (e.g., `foo_v2_new` that only exists in 2.x). Stick to symbols stable across the version range named in `version_hint`.

### Step 5 — Update the index

Add a line to `corpus/index.json`:

```json
{ "library": "libxml2", "path": "libxml2.json" }
```

Keep the array sorted alphabetically by `library` for diff-friendliness.

### Step 6 — Pre-flight validate

```bash
./scripts/validate.sh
```

This runs the same JSON Schema + invariants checks as CI. Fix any errors locally first.

### Step 7 — Open the PR

Use this PR title format: `add fingerprint: <library>`.

PR body template:

```markdown
## Library
<library name> — link to upstream homepage

## Rationale
Why waybill should identify this library (real-world prevalence, supply-chain interest).

## Symbol selection
- N symbols included; min_symbols=K.
- Symbols sourced from <upstream-header-file>.
- Version range: <hint>.

## Verification
Show a binary you confirmed waybill can identify via this record (binary name + `readelf --dyn-syms` output excerpt).
```

CI runs:

1. JSON Schema validation against `schema/fingerprint-record.v1.json` and `schema/index.v1.json`.
2. Cross-field invariants per `scripts/validate-invariants.sh`.
3. `(library, variant)` uniqueness check against existing corpus.

A reviewer (currently the maintainers; eventually a rotating set) approves; CI must be green; merge.

## Own symbol sets

`symbols/<slug>.json` holds the symbol evidence of waybill's spec 1963: for
each library file, the entry's *own* symbols, those every observed build
defines and no build of another entry defines. No released waybill reads
this directory yet; it stays beside `libraries/` until one does.

- **A derived set is never edited by hand.** Its `defined` is computed from
  the builds it lists. Each build names a symbol list,
  `observations/symbols/<sha256>.txt`, read from the binary by `readelf`,
  `nm` or `llvm-readobj` in the `census-1963` workflow of
  `kusari-sandbox/waybill-fixture-therock-sdk`.
- **To add a build or an entry:** add its symbol list and its line in
  `observations/index.json` (`measurements/own-sets/extract.py` writes both
  from a census run), list the build in the set, then run
  `python3 -I -B scripts/derive_symbols.py --write`. Adding a build to one
  entry can shrink another entry's set; commit every file the tool changes.
- **What says which library a build is** must not be its symbols: the
  package manager's database, a Homebrew keg, the file's own version
  banner, or the upstream tag a control was built from.
- **CI runs** `scripts/derive_symbols.py`, which fails when a `defined`
  differs from what its builds give or when two entries share a symbol, and
  re-runs `measurements/own-sets/margins.py`, which must reproduce the
  committed margins.
- **`symbols/index.json`** lists the entry files and is written by the same
  `--write`. A new entry with no file in `libraries/` also needs `names`:
  the names pkg-config and CMake give the library. A pkg-config module an
  entry in `libraries/` does not list goes in
  `measurements/own-sets/names.json`, with the upstream file it comes from.
- **A curated set** (`curated` block) carries one of waybill's existing
  records unchanged, with the record as its provenance.
- **`versions`** (OpenSSL only) is never edited by hand either. When a new
  OpenSSL release series appears, or a series gets a later last release,
  update `TAGS` in `measurements/versions/fetch_ledgers.py`, run it, then
  `python3 -I -B scripts/derive_versions.py --write` and
  `python3 -I -B measurements/versions/placement.py`, and commit what
  changes.

## CPE pairs

`cpe/<slug>.json` gives the NVD vendor and product pairs for the
`pkg:generic` component named `<slug>` (waybill spec 1967). The first pair
is the primary CPE; the rest are secondary candidates. A wrong pair fails
silently: a CPE matcher finds nothing, which looks the same as a clean
component. So a pair is added only with its observation.

- **Find the vendor by asking, never by assuming** it equals the name. It
  usually does not: `bash` is `gnu`, `libxml2` is `xmlsoft`, `expat` is
  `libexpat_project`.
- **Probe the pair:** `scripts/probe-cpe-dictionary.sh <vendor>:<product>`
  prints NVD's dictionary entry count, with a positive and a negative
  control. A pair with 0 entries cannot be added.
- **Read the titles:** `python3 -I -B measurements/cpe/cpe-titles.py
  <product>` prints the titles NVD gives the name under each vendor. The
  titles decide, not the count: a name can be in the dictionary many times
  over and never be this software.
- **Commit both observations** under `measurements/cpe/<directory>/` and
  cite them on the pair:
  - `dictionary_evidence`: a tab-separated file under the header
    `# product<TAB>vendor<TAB>dictionary-entries`, holding the count
    recorded as `dictionary_entries`;
  - `title_evidence`: the file holding the `=== <product> (` title query;
  - `observed`: the date of the probe.
- **Several vendors:** list first the one NVD's records cite most.
- **Add the file to `cpe/index.json`,** which is sorted by slug.
- **Identifiers only.** No field, identifier or count about
  vulnerabilities belongs in `cpe/`.
- **Rejected names** are in `measurements/cpe/rejected.json`, each with its
  reason: `ninja`, `cmake`, `libxcrypt`, `warp` and `cmark-gfm` are all in
  NVD's dictionary as other software. The checker refuses an entry for any
  of them. A name rejected after its titles were read is added there.
- **Names stay unambiguous.** No name may be a slug in `cpe/`, `libraries/`
  or `symbols/` and also a name another library lists: waybill looks a
  component up by its own name first, then by the one library listing it.
- **CI runs** `scripts/check_cpe.py`, and `measurements/cpe/mutations.py`,
  which breaks the data one rule at a time and must see the checker fail.

## Updating an existing library

Same flow — modify the existing `corpus/<library>.json`. PRs that LOOSEN `min_symbols` (allow MORE false positives) get extra scrutiny; PRs that TIGHTEN it are easier to merge.

## Removing a library

Open an issue first explaining the rationale (the library is identified more reliably another way, the upstream library is end-of-life and out-of-scope, the record has unacceptable false-positive rates that can't be addressed by tightening `min_symbols`). After issue triage, open a PR removing both the corpus file AND the index entry.

## Schema evolution

The schema is versioned by filename (`fingerprint-record.v1.json`, future `v2`). Breaking schema changes:

1. Land `fingerprint-record.v2.json` alongside `v1`.
2. Coordinate with waybill maintainers — waybill MUST handle both schemas before any v2 records merge.
3. Migrate corpus files to v2 in a follow-up PR.
4. Eventually deprecate v1.

This is significant work; coordinate via issue first.

## Code of conduct

This repository follows the same standards of conduct as the upstream
[waybill](https://github.com/kusari-oss/waybill) project. Be kind;
review patiently; assume good faith.
