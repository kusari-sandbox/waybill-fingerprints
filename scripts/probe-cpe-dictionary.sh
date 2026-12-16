#!/usr/bin/env bash
# Ask NVD whether each `(vendor, product)` pair in `cpe/` exists in its CPE
# dictionary.
#
# Usage:  scripts/probe-cpe-dictionary.sh [vendor:product ...]
#         scripts/probe-cpe-dictionary.sh            # every pair in cpe/
# Prints: one `vendor:product<TAB>entries` line per pair, plus a positive
#         and a negative control. Exit 1 if any pair returned zero.
#
# WHY THIS EXISTS. `cpe/` is what makes a binary-derived
# `pkg:generic/<slug>@<version>` component reachable by a CPE matcher, and
# a wrong vendor or product there fails silently: the matcher returns
# zero, indistinguishable from a clean component. The vendor is usually not
# the package name (`bash` is `gnu`, `expat` is `libexpat_project`), and a
# name taken from a recipe or a display name matches nothing.
#
# So a pair may only be in `cpe/` if NVD's dictionary has it. This script
# is how that is established. Its output is recorded on each pair
# (`dictionary_entries`, `observed`, and the committed
# `dictionary_evidence` file), so `scripts/check_cpe.py` can enforce it
# without a network call.
#
# WHAT THIS DOES NOT ESTABLISH.
# - That the pair is the same software. Read the titles
#   (`measurements/cpe/cpe-titles.py <product>`): `ninja` is in the
#   dictionary three times over, and none is the build tool.
# - That the pair carries advisories. Dictionary presence and advisory
#   coverage are different questions; `--cves` asks the second, and it is
#   not what the checker asserts.
#
# Unauthenticated NVD allows 5 requests per rolling 30s, so this sleeps
# between calls. Set NVD_API_KEY to go faster.
set -euo pipefail

CVES=0
if [ "${1:-}" = "--cves" ]; then CVES=1; shift; fi

pairs=("$@")
if [ "${#pairs[@]}" -eq 0 ]; then
  # Read the data rather than restating it: a pair added without being
  # probed is the thing this script exists to catch.
  src="$(dirname "$0")/../cpe"
  listed="$(python3 -I - "$src" <<'PY'
import json, pathlib, sys
root = pathlib.Path(sys.argv[1])
seen = set()
for e in json.loads((root / "index.json").read_text())["entries"]:
    for p in json.loads((root / e["path"]).read_text())["pairs"]:
        key = f"{p['vendor']}:{p['product']}"
        if key not in seen:
            seen.add(key)
            print(key)
PY
  )"
  while IFS= read -r pair; do pairs+=("$pair"); done <<<"$listed"
fi

# A pair NVD certainly has, and one it certainly does not: without both,
# a run of zeroes looks the same as a broken query or a throttled key.
pairs+=("openssl:openssl" "waybill-fixture-vendor:waybill-fixture-product")

sleep_s=7
auth=()
if [ -n "${NVD_API_KEY:-}" ]; then auth=(-H "apiKey: ${NVD_API_KEY}"); sleep_s=1; fi

base=https://services.nvd.nist.gov/rest/json
failed=0
first=1
for pair in "${pairs[@]}"; do
  vendor="${pair%%:*}"
  product="${pair##*:}"
  [ "$first" = 1 ] || sleep "$sleep_s"
  first=0

  if [ "$CVES" = 1 ]; then
    url="$base/cves/2.0"
    arg="virtualMatchString=cpe:2.3:a:${vendor}:${product}:*:*:*:*:*:*:*:*"
  else
    url="$base/cpes/2.0"
    arg="cpeMatchString=cpe:2.3:a:${vendor}:${product}"
  fi

  total=$(curl -sS --max-time 40 --get "$url" "${auth[@]+"${auth[@]}"}" \
            --data-urlencode "$arg" --data-urlencode 'resultsPerPage=1' \
          | python3 -I -c 'import sys,json; print(json.load(sys.stdin)["totalResults"])' \
          || echo "ERR")
  printf '%s\t%s\n' "$pair" "$total"
  if [ "$total" = "ERR" ] || [ "$total" = "0" ]; then
    case "$pair" in
      waybill-fixture-*) ;;   # the negative control must be 0
      *) failed=1 ;;
    esac
  elif [ "${pair#waybill-fixture-}" != "$pair" ]; then
    echo "negative control matched: the query is not filtering" >&2
    failed=1
  fi
done

exit "$failed"
