#!/usr/bin/env bash
# validate-invariants.sh — cross-field invariants for the corpus.
#
# Runs in CI after the JSON Schema validation. Schema covers per-field
# shape; this script covers cross-field rules:
#
#   - symbols.length >= min_symbols  (mathematical floor; can't match
#     more symbols than the record lists. The earlier draft floor of
#     2*min_symbols turned out to be overly aggressive — the existing
#     milestone-099 in-source corpus uses an 80% match floor (8 of 10)
#     which is a well-established curator convention.)
#   - (library, variant) uniqueness across all corpus files
#   - corpus/index.json enumerates exactly the corpus/*.json files
#   - common-prefix tripwire: no symbol is BARE-equal to a blocklisted
#     term. Namespaced symbols (e.g., `gnutls_init`) are fine.
#   - PURL form validity (basic; full validation deferred to
#     mikebom-cli's `Purl::new` at load time)

set -euo pipefail

CORPUS_DIR="corpus"
INDEX_FILE="${CORPUS_DIR}/index.json"

# Blocklisted bare-symbol terms (curator-overridable per-record with
# a `# tripwire-ok: <reason>` line in `notes:`; not implemented in this
# bootstrap version — blocklist is hard for now).
BLOCKLIST=("init" "start" "open" "close" "read" "write" "error" "version" "info" "debug")

if [[ ! -f "${INDEX_FILE}" ]]; then
  echo "FAIL: ${INDEX_FILE} not found" >&2
  exit 1
fi

if ! command -v jq >/dev/null 2>&1; then
  echo "FAIL: jq not available" >&2
  exit 1
fi

fail=0

# 1. Each corpus/*.json (except index.json) is enumerated in index.json,
#    and each index entry has a matching file.
declare -a index_paths=()
while IFS= read -r path; do
  index_paths+=("${path}")
done < <(jq -r '.entries[].path' "${INDEX_FILE}")

declare -a fs_paths=()
for f in "${CORPUS_DIR}"/*.json; do
  base="$(basename "${f}")"
  [[ "${base}" == "index.json" ]] && continue
  fs_paths+=("${base}")
done

for p in "${index_paths[@]}"; do
  if [[ ! -f "${CORPUS_DIR}/${p}" ]]; then
    echo "FAIL: index.json references ${p} but corpus/${p} does not exist" >&2
    fail=1
  fi
done

for p in "${fs_paths[@]}"; do
  if ! printf '%s\n' "${index_paths[@]}" | grep -qxF "${p}"; then
    echo "FAIL: corpus/${p} exists on disk but is not enumerated in index.json" >&2
    fail=1
  fi
done

# 2. Per-file invariants.
declare -A seen_library_variant
for f in "${CORPUS_DIR}"/*.json; do
  base="$(basename "${f}")"
  [[ "${base}" == "index.json" ]] && continue

  library="$(jq -r '.library' "${f}")"
  variant="$(jq -r '.variant // ""' "${f}")"
  min_symbols="$(jq -r '.min_symbols' "${f}")"
  symbols_count="$(jq '.symbols | length' "${f}")"
  target_purl="$(jq -r '.target_purl' "${f}")"

  # 2a. library matches filename stem
  stem="${base%.json}"
  if [[ "${library}" != "${stem}" ]]; then
    echo "FAIL: ${f}: library='${library}' does not match filename stem '${stem}'" >&2
    fail=1
  fi

  # 2b. symbols.length >= min_symbols (mathematical floor — can't
  #     match more symbols than the record lists).
  if (( symbols_count < min_symbols )); then
    echo "FAIL: ${f}: symbols.length (${symbols_count}) < min_symbols (${min_symbols}) — record can never match" >&2
    fail=1
  fi

  # 2c. (library, variant) uniqueness
  key="${library}|${variant}"
  if [[ -n "${seen_library_variant[${key}]+_}" ]]; then
    echo "FAIL: ${f}: duplicate (library='${library}', variant='${variant}') — also in ${seen_library_variant[${key}]}" >&2
    fail=1
  fi
  seen_library_variant[${key}]="${f}"

  # 2d. PURL form basic check (starts with pkg: and has a /)
  if [[ ! "${target_purl}" =~ ^pkg:[a-z][a-z0-9\-]*\/ ]]; then
    echo "FAIL: ${f}: target_purl='${target_purl}' does not match basic PURL pattern" >&2
    fail=1
  fi

  # 2e. tripwire: no symbol is bare-equal to a blocklisted term
  while IFS= read -r sym; do
    for blocked in "${BLOCKLIST[@]}"; do
      if [[ "${sym}" == "${blocked}" ]]; then
        echo "FAIL: ${f}: symbol '${sym}' is in the common-prefix tripwire blocklist" >&2
        fail=1
      fi
    done
  done < <(jq -r '.symbols[]' "${f}")
done

if (( fail != 0 )); then
  echo "" >&2
  echo "Cross-field invariants failed. See messages above." >&2
  exit 1
fi

echo "All cross-field invariants pass (${#fs_paths[@]} library files validated)."
