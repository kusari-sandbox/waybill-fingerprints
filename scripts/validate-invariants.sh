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

# 3. libraries/: the identity entries (waybill spec 1962). The schema covers
#    each file's shape; these are the rules across fields and files. waybill
#    itself also runs every sample through its engine when it loads them.
LIB_DIR="libraries"
LIB_INDEX="${LIB_DIR}/index.json"
if [[ -f "${LIB_INDEX}" ]]; then
  declare -a lib_index_paths=()
  while IFS= read -r path; do
    lib_index_paths+=("${path}")
  done < <(jq -r '.entries[].path' "${LIB_INDEX}")
  declare -a lib_fs_paths=()
  for f in "${LIB_DIR}"/*.json; do
    base="$(basename "${f}")"
    [[ "${base}" == "index.json" ]] && continue
    lib_fs_paths+=("${base}")
  done

  # 3a. The index lists exactly the files present.
  for p in "${lib_index_paths[@]}"; do
    if [[ ! -f "${LIB_DIR}/${p}" ]]; then
      echo "FAIL: ${LIB_INDEX} references ${p} but ${LIB_DIR}/${p} does not exist" >&2
      fail=1
    fi
  done
  for p in "${lib_fs_paths[@]}"; do
    if ! printf '%s\n' "${lib_index_paths[@]}" | grep -qxF "${p}"; then
      echo "FAIL: ${LIB_DIR}/${p} exists on disk but is not listed in ${LIB_INDEX}" >&2
      fail=1
    fi
  done

  declare -A seen_slug
  declare -a prefixes=() prefix_files=()
  for f in "${LIB_DIR}"/*.json; do
    base="$(basename "${f}")"
    [[ "${base}" == "index.json" ]] && continue
    slug="$(jq -r '.slug' "${f}")"

    # 3b. The slug is the file name and the index's slug for it; the first
    #     name is the slug.
    if [[ "${slug}" != "${base%.json}" ]]; then
      echo "FAIL: ${f}: slug='${slug}' does not match filename stem '${base%.json}'" >&2
      fail=1
    fi
    listed="$(jq -r --arg p "${base}" '.entries[] | select(.path == $p) | .slug' "${LIB_INDEX}")"
    if [[ -n "${listed}" && "${listed}" != "${slug}" ]]; then
      echo "FAIL: ${f}: ${LIB_INDEX} lists it as '${listed}', the file says '${slug}'" >&2
      fail=1
    fi
    if [[ "$(jq -r '.names[0]' "${f}")" != "${slug}" ]]; then
      echo "FAIL: ${f}: names[0] is not the slug" >&2
      fail=1
    fi

    # 3c. Slugs are unique.
    if [[ -n "${seen_slug[${slug}]+_}" ]]; then
      echo "FAIL: ${f}: slug '${slug}' also in ${seen_slug[${slug}]}" >&2
      fail=1
    fi
    seen_slug[${slug}]="${f}"

    # 3d. Every name but the slug has a source.
    while IFS= read -r name; do
      if [[ "$(jq -r --arg n "${name}" '.evidence.alias_sources[$n] // empty' "${f}")" == "" ]]; then
        echo "FAIL: ${f}: name '${name}' has no source in evidence.alias_sources" >&2
        fail=1
      fi
    done < <(jq -r '.names[1:][]' "${f}")

    prefix="$(jq -r '.banner.prefix // empty' "${f}")"
    if [[ -n "${prefix}" ]]; then
      prefixes+=("${prefix}")
      prefix_files+=("${f}")
    fi
  done

  # 3e. No banner prefix equals or begins another.
  for ((i = 0; i < ${#prefixes[@]}; i++)); do
    for ((j = i + 1; j < ${#prefixes[@]}; j++)); do
      a="${prefixes[i]}"
      b="${prefixes[j]}"
      if [[ "${b}" == "${a}"* || "${a}" == "${b}"* ]]; then
        echo "FAIL: prefix '${a}' (${prefix_files[i]}) and '${b}' (${prefix_files[j]}): one equals or begins the other" >&2
        fail=1
      fi
    done
  done
  echo "Library invariants checked (${#lib_fs_paths[@]} library entries)."
fi

if (( fail != 0 )); then
  echo "" >&2
  echo "Cross-field invariants failed. See messages above." >&2
  exit 1
fi

echo "All cross-field invariants pass (${#fs_paths[@]} library files validated)."
