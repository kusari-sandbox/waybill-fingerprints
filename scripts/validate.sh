#!/usr/bin/env bash
# validate.sh — local pre-flight validator. Matches what CI runs.
#
# Usage: ./scripts/validate.sh
#
# Requires:
#   - jq (cross-platform)
#   - python3 (standard library only)
#   - npx + ajv-cli (Node.js) — bundled via `npm install -g ajv-cli`
#     or via `npx --yes -p ajv-cli@5 ajv ...`
#
# Exits 0 on success, non-zero on any validation failure.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${REPO_ROOT}"

if ! command -v jq >/dev/null 2>&1; then
  echo "FAIL: jq not installed (brew install jq / apt install jq)" >&2
  exit 1
fi

if ! command -v npx >/dev/null 2>&1; then
  echo "FAIL: npx not installed (install Node.js)" >&2
  exit 1
fi

echo "=== JSON Schema validation (per-library files) ==="
shopt -s nullglob
for f in corpus/*.json; do
  base="$(basename "${f}")"
  [[ "${base}" == "index.json" ]] && continue
  echo "  ${f}"
  npx --yes -p ajv-cli@5 ajv validate \
    -s schema/fingerprint-record.v1.json \
    -d "${f}" \
    --spec=draft2020 \
    --strict=true >/dev/null
done

echo ""
echo "=== JSON Schema validation (index) ==="
echo "  corpus/index.json"
npx --yes -p ajv-cli@5 ajv validate \
  -s schema/index.v1.json \
  -d corpus/index.json \
  --spec=draft2020 \
  --strict=true >/dev/null

echo ""
echo "=== JSON Schema validation (library entries and index) ==="
for f in libraries/*.json; do
  base="$(basename "${f}")"
  schema="schema/library-entry.v1.json"
  [[ "${base}" == "index.json" ]] && schema="schema/library-index.v1.json"
  echo "  ${f}"
  npx --yes -p ajv-cli@5 ajv validate \
    -s "${schema}" \
    -d "${f}" \
    --spec=draft2020 \
    --strict=true >/dev/null
done

echo ""
echo "=== JSON Schema validation (own symbol sets) ==="
for f in symbols/*.json; do
  schema="schema/symbol-sets.v1.json"
  [[ "$(basename "${f}")" == "index.json" ]] && schema="schema/symbol-index.v1.json"
  echo "  ${f}"
  npx --yes -p ajv-cli@5 ajv validate \
    -s "${schema}" \
    -d "${f}" \
    --spec=draft2020 \
    --strict=true >/dev/null
done

echo ""
echo "=== Own symbol sets: derivation, disjointness, margins ==="
python3 -I -B scripts/derive_symbols.py
python3 -I -B measurements/own-sets/h1_known_answer.py
python3 -I -B measurements/own-sets/margins.py
python3 -I -B measurements/own-sets/learn_from.py >/dev/null
git diff --exit-code -- measurements/own-sets/margins.json measurements/own-sets/margins.md measurements/own-sets/learn_from.md

echo ""
echo "=== Release series: derivation and placement ==="
python3 -I -B scripts/derive_versions.py
python3 -I -B measurements/versions/placement.py
git diff --exit-code -- measurements/versions/placement.json measurements/versions/placement.md

echo ""
echo "=== JSON Schema validation (CPE pairs) ==="
for f in cpe/*.json; do
  schema="schema/cpe-entry.v1.json"
  [[ "$(basename "${f}")" == "index.json" ]] && schema="schema/cpe-index.v1.json"
  echo "  ${f}"
  npx --yes -p ajv-cli@5 ajv validate \
    -s "${schema}" \
    -d "${f}" \
    --spec=draft2020 \
    --strict=true >/dev/null
done

echo ""
echo "=== CPE pairs: evidence, and what the checker catches ==="
python3 -I -B scripts/check_cpe.py
python3 -I -B measurements/cpe/mutations.py
git diff --exit-code -- measurements/cpe/mutations.md

echo ""
echo "=== Cross-field invariants ==="
bash scripts/validate-invariants.sh

echo ""
echo "✓ all checks passed"
